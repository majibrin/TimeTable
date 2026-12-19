import math
import random
import time


class TimetableEngine:
    def __init__(
        self,
        initial_temp=1000.0,
        cooling_rate=0.95,
        min_temp=0.01,
        constraint_weights=None,
        iterations_per_temperature=500
    ):
        if not all(math.isfinite(v) for v in (
            initial_temp, cooling_rate, min_temp
        )):
            raise ValueError("Invalid temperature parameters.")

        if not 0 < min_temp < initial_temp:
            raise ValueError("Invalid temperature range.")

        if not 0 < cooling_rate < 1:
            raise ValueError("Invalid cooling rate.")

        if not 1 <= iterations_per_temperature <= 5000:
            raise ValueError("Invalid iteration count.")

        self.initial_temp = initial_temp
        self.cooling_rate = cooling_rate
        self.min_temp = min_temp
        self.iterations_per_temperature = iterations_per_temperature

        self.w = {
            'venue_clash': 1000,
            'cohort_clash': 1000,
            'venue_capacity': 200,
            'faculty_break': 1000,
            'lecture_hours': 1000,
            'same_day_split': 100,
            'saturday_lectures': 50,
            'idle_gaps': 30,
        }

        if constraint_weights:
            self.w.update(constraint_weights)

        if any(
            not math.isfinite(v) or v < 0
            for v in self.w.values()
        ):
            raise ValueError("Invalid constraint weights.")

        self.last_metrics = {}

        self._time_cache = {
            duration: [
                start for start in range(10)
                if start + duration <= 10
                and 5 not in range(start, start + duration)
            ]
            for duration in range(1, 6)
        }

    def _allowed_time_slots(self, duration):
        if duration not in self._time_cache:
            raise ValueError("Invalid session duration.")

        return self._time_cache[duration]

    def _eligible(self, level, department, offerings, venue_department):
        if level == '100L':
            return venue_department is None

        if level == '200L':
            if len(offerings) > 1:
                return venue_department is None

            if len(offerings) == 1:
                return venue_department in (
                    None, next(iter(offerings))
                )

        if level in ('300L', '400L'):
            return (
                venue_department is not None
                and venue_department == department
            )

        return True

    def _generate_initial_state(self, sessions_data, venue_ids):
        state = []

        for session in sessions_data:
            duration = int(session.get('duration', 1))

            state.append({
                **session,
                'group_kind': session.get('group_kind', 'COHORT'),
                'duration': duration,
                'venue_id': random.choice(venue_ids),
                'day_index': random.randrange(6),
                'time_slot_index': random.choice(
                    self._allowed_time_slots(duration)
                ),
            })

        return state

    def _generate_neighbor(self, current_state, venue_ids):
        if not current_state:
            return []

        neighbor = current_state.copy()
        index = random.randrange(len(neighbor))
        session = dict(neighbor[index])

        if random.randrange(2):
            session['venue_id'] = random.choice(venue_ids)
        else:
            session['day_index'] = random.randrange(6)
            session['time_slot_index'] = random.choice(
                self._allowed_time_slots(session['duration'])
            )

        neighbor[index] = session
        return neighbor

    def _prepare(
        self, sessions, venue_caps, cohort_caps,
        venue_depts=None, course_levels=None,
        course_depts=None, course_offering_depts=None
    ):
        prepared = []

        for session in sessions:
            course = session['course_id']
            kind = session.get('group_kind', 'COHORT')
            cohorts = tuple(sorted(set(session['cohort_ids'])))

            level = session.get(
                'level', (course_levels or {}).get(course)
            )

            department = session.get(
                'course_dept_id',
                (course_depts or {}).get(course)
            )

            offerings = session.get(
                'offering_dept_ids',
                (course_offering_depts or {}).get(course, [])
            )

            population = (
                sum(cohort_caps.get(c, 0) for c in cohorts)
                if kind == 'COHORT' else 0
            )

            eligible = [
                venue for venue in venue_caps
                if venue_depts is None or self._eligible(
                    level, department, offerings,
                    venue_depts.get(venue)
                )
            ]

            eligible_set = set(eligible)

            prepared.append({
                'cohorts': tuple((kind, c) for c in cohorts),
                'split': (course, kind, cohorts),
                'eligible': eligible,
                'venue_violations': {
                    venue: int(venue not in eligible_set)
                    for venue in venue_caps
                },
                'capacity_violations': {
                    venue: int(population > capacity)
                    for venue, capacity in venue_caps.items()
                },
            })

        return prepared

    def evaluate(
        self, state, venue_caps, cohort_caps,
        venue_depts=None, course_levels=None,
        course_depts=None, course_offering_depts=None
    ):
        prepared = self._prepare(
            state, venue_caps, cohort_caps,
            venue_depts, course_levels,
            course_depts, course_offering_depts
        )

        ledger = _EnergyLedger(self.w)

        for session, metadata in zip(state, prepared):
            ledger.change(session, metadata, 1)

        return ledger.metrics()

    def calculate_energy(
        self, state, venue_caps, cohort_caps,
        venue_depts=None, course_levels=None,
        course_depts=None, course_offering_depts=None
    ):
        return self.evaluate(
            state, venue_caps, cohort_caps,
            venue_depts, course_levels,
            course_depts, course_offering_depts
        )['energy']

    def run_optimization(
        self,
        sessions_data,
        venues,
        level_cohorts,
        total_lecturers=0,
        progress_callback=None
    ):
        started = time.monotonic()

        sessions_data = list(sessions_data)
        venues = list(venues)

        if not sessions_data:
            raise ValueError("No sessions to optimize.")

        if not venues:
            raise ValueError("No venues available.")

        venue_ids = [v.id for v in venues]
        venue_caps = {v.id: v.capacity for v in venues}
        venue_depts = {v.id: v.department_id for v in venues}
        cohort_caps = {
            c.id: c.student_count for c in level_cohorts
        }

        stages = math.ceil(
            (
                math.log(self.min_temp)
                - math.log(self.initial_temp)
            ) / math.log(self.cooling_rate)
        )

        total_iterations = (
            stages * self.iterations_per_temperature
        )

        if total_iterations > 2000000:
            raise ValueError("Optimization budget is too large.")

        prepared = self._prepare(
            sessions_data, venue_caps,
            cohort_caps, venue_depts
        )

        current = self._generate_initial_state(
            sessions_data, venue_ids
        )

        # Start with eligible venues wherever possible.
        for session, metadata in zip(current, prepared):
            if metadata['eligible']:
                session['venue_id'] = random.choice(
                    metadata['eligible']
                )

        ledger = _EnergyLedger(self.w)

        for session, metadata in zip(current, prepared):
            ledger.change(session, metadata, 1)

        best = current.copy()
        best_metrics = ledger.metrics()
        best_rank = (ledger.hard, ledger.energy)

        temperature = self.initial_temp
        iteration = 0

        def report(completed=False):
            self.last_metrics = {
                **best_metrics,
                'iteration': iteration,
                'total_iterations': total_iterations,
                'temperature': temperature,
                'progress': (
                    100 if completed else
                    min(99, round(
                        iteration / total_iterations * 100, 2
                    ))
                ),
                'elapsed_seconds': round(
                    time.monotonic() - started, 2
                ),
                'sessions_generated': len(best),
                'completed': completed,
            }

            if progress_callback:
                progress_callback(dict(self.last_metrics))

        report()
        last_report = time.monotonic()

        for _ in range(stages):
            if best_rank == (0, 0):
                break

            for _ in range(self.iterations_per_temperature):
                iteration += 1

                index = random.randrange(len(current))
                old = current[index]
                metadata = prepared[index]
                new = dict(old)

                if random.randrange(2):
                    new['venue_id'] = random.choice(
                        metadata['eligible'] or venue_ids
                    )
                else:
                    new['day_index'] = random.randrange(6)
                    new['time_slot_index'] = random.choice(
                        self._allowed_time_slots(new['duration'])
                    )

                old_energy = ledger.energy

                # Remove old lecture contribution.
                ledger.change(old, metadata, -1)

                # Add proposed lecture contribution.
                ledger.change(new, metadata, 1)

                delta = ledger.energy - old_energy

                if (
                    delta <= 0
                    or random.random() < math.exp(
                        -delta / temperature
                    )
                ):
                    current[index] = new

                    rank = (ledger.hard, ledger.energy)

                    if rank < best_rank:
                        best_rank = rank
                        best = current.copy()
                        best_metrics = ledger.metrics()

                else:
                    # Reject move and restore previous state.
                    ledger.change(new, metadata, -1)
                    ledger.change(old, metadata, 1)

                if best_rank == (0, 0):
                    break

            temperature *= self.cooling_rate

            now = time.monotonic()

            if now - last_report >= 1:
                report()
                last_report = now

        report(completed=True)

        return best, best_metrics['energy']


class _EnergyLedger:
    HARD_KEYS = (
        'venue_clash',
        'venue_eligibility',
        'cohort_clash',
        'faculty_break',
        'lecture_hours',
    )

    SOFT_KEYS = (
        'venue_capacity',
        'same_day_split',
        'saturday_lectures',
    )

    def __init__(self, weights):
        self.weights = dict(weights)
        self.weights['venue_eligibility'] = weights['venue_clash']

        self.counts = {
            key: 0
            for key in self.HARD_KEYS + self.SOFT_KEYS
        }

        self.venue_grid = {}
        self.cohort_grid = {}
        self.course_days = {}

        self.energy = 0
        self.hard = 0

    def adjust(self, key, amount):
        if not amount:
            return

        self.counts[key] += amount
        self.energy += amount * self.weights[key]

        if key in self.HARD_KEYS:
            self.hard += amount

    def occupancy(self, grid, key, constraint, direction):
        previous = grid.get(key, 0)
        updated = previous + direction

        # Number of excess simultaneous occupancies.
        difference = (
            max(0, updated - 1)
            - max(0, previous - 1)
        )

        self.adjust(constraint, difference)

        if updated:
            grid[key] = updated
        else:
            grid.pop(key, None)

    def change(self, session, metadata, direction):
        day = session['day_index']
        start = session['time_slot_index']
        duration = session['duration']
        venue = session['venue_id']

        self.adjust(
            'venue_eligibility',
            direction * metadata['venue_violations'].get(
                venue, 1
            )
        )

        self.adjust(
            'venue_capacity',
            direction * metadata['capacity_violations'].get(
                venue, 0
            )
        )

        if day == 5:
            self.adjust('saturday_lectures', direction)

        if not 0 <= day <= 5 or duration < 1:
            self.adjust('lecture_hours', direction)

        self.occupancy(
            self.course_days,
            (metadata['split'], day),
            'same_day_split',
            direction
        )

        for hour in range(start, start + duration):
            if not 0 <= hour < 10:
                self.adjust('lecture_hours', direction)
                continue

            if hour == 5:
                self.adjust('faculty_break', direction)

            if venue is not None:
                self.occupancy(
                    self.venue_grid,
                    (venue, day, hour),
                    'venue_clash',
                    direction
                )

            for cohort in metadata['cohorts']:
                self.occupancy(
                    self.cohort_grid,
                    (cohort, day, hour),
                    'cohort_clash',
                    direction
                )

    def metrics(self):
        hard = {
            key: self.counts[key]
            for key in self.HARD_KEYS
            if self.counts[key]
        }

        soft = {
            key: self.counts[key]
            for key in self.SOFT_KEYS
            if self.counts[key]
        }

        hard_penalty = sum(
            count * self.weights[key]
            for key, count in hard.items()
        )

        soft_penalty = sum(
            count * self.weights[key]
            for key, count in soft.items()
        )

        return {
            'hard_conflicts': sum(hard.values()),
            'soft_conflicts': sum(soft.values()),
            'hard_penalty': hard_penalty,
            'soft_penalty': soft_penalty,
            'energy': hard_penalty + soft_penalty,
            'hard_breakdown': hard,
            'soft_breakdown': soft,
        }

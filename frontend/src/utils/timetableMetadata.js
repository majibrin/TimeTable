import API from '../api/client';

export async function getActiveAcademicPeriod() {
  const { data } = await API.get('sessions/');

  for (const session of data) {
    const semester = session.semesters?.find(
      item => item.is_active
    );

    if (semester) {
      return {
        semesterId: semester.id,
        semester: semester.name,
        academicSession: session.name,
      };
    }
  }

  throw new Error('No active academic semester configured.');
}

export async function getTimetableMetadata(
  schedules,
  { departmentId, level = 'ALL' } = {}
) {
  if (!schedules.length) {
    throw new Error('No timetable available to export.');
  }

  const semesterIds = [
    ...new Set(schedules.map(slot => slot.semester))
  ];

  if (semesterIds.length !== 1 || !semesterIds[0]) {
    throw new Error(
      'The timetable contains missing or mixed semester information.'
    );
  }

  const publicationStates = [
    ...new Set(schedules.map(slot => slot.is_published))
  ];

  if (
    publicationStates.length !== 1 ||
    typeof publicationStates[0] !== 'boolean'
  ) {
    throw new Error(
      'Cannot export mixed draft and published timetables.'
    );
  }

  const [sessionsRes, departmentsRes, facultiesRes] =
    await Promise.all([
      API.get('sessions/'),
      API.get('departments/'),
      API.get('faculties/'),
    ]);

  const session = sessionsRes.data.find(item =>
    item.semesters?.some(
      semester => String(semester.id) === String(semesterIds[0])
    )
  );

  const semester = session?.semesters.find(
    item => String(item.id) === String(semesterIds[0])
  );

  if (!session || !semester) {
    throw new Error('Academic session information unavailable.');
  }

  const department = departmentsRes.data.find(
    item => String(item.id) === String(departmentId)
  );

  if (departmentId && !department) {
    throw new Error('Department information unavailable.');
  }

  const faculty = facultiesRes.data.find(
    item => String(item.id) === String(department?.faculty)
  );

  if (department && !faculty) {
    throw new Error('Faculty information unavailable.');
  }

  return {
    institution: 'Gombe State University',
    faculty: faculty?.name || '',
    department: department?.name || '',
    departmentCode: department?.code || 'Master',
    academicSession: session.name,
    semester: semester.name,
    level: level === 'ALL' ? 'ALL LEVELS' : level,
    isDraft: !publicationStates[0],
  };
}

export function buildTimetableFilename(meta) {
  const clean = value => String(value || '')
    .trim()
    .replace(/[^a-zA-Z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');

  const semesterCode = {
    FIRST: 'S1',
    SECOND: 'S2',
  }[String(meta.semester).toUpperCase()]
    || clean(meta.semester);

  return [
    'Jadwal',
    clean(meta.departmentCode || 'Master'),
    meta.level === 'ALL LEVELS'
      ? 'AllLevels'
      : clean(meta.level),
    clean(meta.academicSession),
    semesterCode,
    meta.isDraft ? 'Draft' : '',
  ].filter(Boolean).join('-') + '.pdf';
}

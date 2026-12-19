import jsPDF from 'jspdf';
import autoTable from 'jspdf-autotable';
import { buildTimetableFilename } from './timetableMetadata';

const DAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT'];

const TIMES = Array.from(
  { length: 10 },
  (_, index) => `${String(index + 8).padStart(2, '0')}:00`
);

const NAVY = [15, 23, 42];
const INDIGO = [79, 70, 229];

function formatSessionLabel(session, continuation = false) {
  const parts = [
    session.course_code || 'COURSE',
  ];

  if (continuation) {
    parts[0] += ' (cont.)';
  }

  if (session.course_title && !continuation) {
    parts.push(session.course_title);
  }

  if (session.student_group_detail) {
    parts.push(
      String(session.student_group_detail)
        .split(' — ')
        .pop()
    );
  }

  parts.push(session.room || 'TBD');

  return parts.join('\n');
}

function drawBrand(doc, x, y) {
  doc.setFillColor(...NAVY);
  doc.roundedRect(x + 19, y, 7, 26, 2, 2, 'F');
  doc.roundedRect(x + 5, y + 23, 21, 7, 2, 2, 'F');

  for (let index = 0; index < 9; index++) {
    doc.setFillColor(
      ...([0, 1, 4, 8].includes(index) ? INDIGO : NAVY)
    );

    doc.roundedRect(
      x + (index % 3) * 6,
      y + 4 + Math.floor(index / 3) * 6,
      5,
      5,
      1,
      1,
      'F'
    );
  }

  doc.setTextColor(...NAVY);
  doc.setFont('helvetica', 'bold');
  doc.setFontSize(10);
  doc.text('JADWAL', x + 34, y + 12);

  doc.setFont('helvetica', 'normal');
  doc.setFontSize(7);
  doc.text('Optimizing Order', x + 34, y + 23);
}

export function exportTimetablePdf(schedules = [], meta = {}) {
  if (!schedules.length) {
    throw new Error('No timetable available to export.');
  }

  if (!meta.academicSession || !meta.semester) {
    throw new Error('Academic metadata is required.');
  }

  const doc = new jsPDF({
    orientation: 'landscape',
    unit: 'pt',
    format: 'a4',
  });

  const pageWidth = doc.internal.pageSize.getWidth();
  const pageHeight = doc.internal.pageSize.getHeight();
  const margin = 28;
  const tableWidth = pageWidth - margin * 2;
  const dayColumnWidth = 52;
  const hourColumnWidth =
    (tableWidth - dayColumnWidth) / TIMES.length;

  const levelText = meta.level || 'ALL LEVELS';

  const title =
    `${levelText} ${meta.semester} SEMESTER LECTURE TIMETABLE`
      .toUpperCase();

  doc.setProperties({
    title: `${title} - ${meta.academicSession}`,
    subject: 'Academic Timetable',
    creator: 'Jadwal',
    keywords: 'Jadwal, academic timetable, scheduling',
  });

  function drawHeader() {
    doc.setFillColor(238, 242, 246);
    doc.rect(margin, 18, tableWidth, 98, 'F');

    drawBrand(doc, margin + 8, 28);

    doc.setTextColor(...NAVY);
    doc.setFont('helvetica', 'bold');
    doc.setFontSize(14);

    doc.text(
      (meta.institution || 'Gombe State University').toUpperCase(),
      pageWidth / 2,
      34,
      { align: 'center' }
    );

    doc.setFontSize(11);
    doc.text(
      (meta.faculty || 'UNIVERSITY MASTER TIMETABLE').toUpperCase(),
      pageWidth / 2,
      51,
      { align: 'center' }
    );

    if (meta.department) {
      doc.setFontSize(10);
      doc.text(
        meta.department.toUpperCase(),
        pageWidth / 2,
        65,
        { align: 'center' }
      );
    }

    doc.setFontSize(10);
    doc.text(
      `${meta.academicSession} ACADEMIC SESSION`,
      pageWidth / 2,
      82,
      { align: 'center' }
    );

    doc.text(title, pageWidth / 2, 98, {
      align: 'center',
    });

    if (meta.isDraft) {
      doc.setTextColor(185, 28, 28);
      doc.setFontSize(9);
      doc.text('DRAFT - NOT PUBLISHED', pageWidth / 2, 110, {
        align: 'center',
      });
    }
  }

  const unique = new Map();

  for (const session of schedules) {
    const key = JSON.stringify([
      session.course_code,
      session.room,
      session.day,
      session.start_time,
      session.duration,
      session.student_group_detail || '',
    ]);

    if (!unique.has(key)) {
      unique.set(key, session);
    }
  }

  const sessions = [...unique.values()];

  const body = DAYS.map(day => [
    day,
    ...TIMES.map(time => {
      const hour = Number(time.slice(0, 2));

      const matches = sessions.filter(session => {
        const start = Number(
          String(session.start_time || '').slice(0, 2)
        );

        const duration = Number(session.duration) || 1;

        return (
          String(session.day).toUpperCase().slice(0, 3) === day &&
          hour >= start &&
          hour < start + duration
        );
      });

      if (time === '13:00' && !matches.length) {
        return {
          content: 'BREAK',
          styles: {
            fillColor: [255, 237, 160],
            fontStyle: 'bold',
          },
        };
      }

      const content = matches.map(session =>
        formatSessionLabel(
          session,
          session.start_time.slice(0, 5) !== time
        )
      ).join('\n----------\n');

      return {
        content,
        styles: {
          fontStyle: matches.length ? 'bold' : 'normal',
        },
      };
    }),
  ]);

  autoTable(doc, {
    head: [['DAY', ...TIMES]],
    body,
    startY: 126,
    margin: {
      top: 126,
      left: margin,
      right: margin,
      bottom: 65,
    },
    tableWidth,
    rowPageBreak: 'avoid',
    styles: {
      fontSize: 7,
      cellPadding: 3,
      lineColor: NAVY,
      lineWidth: 0.4,
      valign: 'middle',
      halign: 'center',
      overflow: 'linebreak',
      textColor: NAVY,
    },
    headStyles: {
      fillColor: [250, 204, 21],
      textColor: NAVY,
      fontStyle: 'bold',
    },
    columnStyles: {
      0: {
        cellWidth: dayColumnWidth,
        fillColor: [191, 219, 254],
        fontStyle: 'bold',
      },
      ...Object.fromEntries(
        TIMES.map((_, index) => [
          index + 1,
          { cellWidth: hourColumnWidth },
        ])
      ),
    },
    didParseCell: data => {
      if (data.section !== 'body') return;

      if (data.column.index === 0) {
        data.cell.styles.fillColor = [191, 219, 254];
      } else if (TIMES[data.column.index - 1] === '13:00') {
        data.cell.styles.fillColor = [255, 237, 160];
      } else {
        data.cell.styles.fillColor =
          data.row.index % 2 === 0
            ? [248, 250, 252]
            : [255, 255, 255];
      }
    },
    willDrawPage: drawHeader,
    didDrawPage: () => {
      const footerY = pageHeight - 42;

      doc.setTextColor(...NAVY);
      doc.setFont('helvetica', 'normal');
      doc.setFontSize(8);

      doc.text(
        'Complaints should be forwarded to the appropriate timetable officer.',
        pageWidth / 2,
        footerY,
        { align: 'center' }
      );

      doc.text(
        meta.isDraft
          ? 'Draft timetable - subject to review and approval.'
          : 'OFFICER SIGNATURE: ______________________________',
        pageWidth / 2,
        footerY + 15,
        { align: 'center' }
      );

      doc.setFontSize(7);
      doc.text(
        'Generated by Jadwal | Optimizing Order',
        margin,
        pageHeight - 10
      );
    },
  });

  const pageCount = doc.getNumberOfPages();

  for (let page = 1; page <= pageCount; page++) {
    doc.setPage(page);
    doc.setFontSize(7);
    doc.setTextColor(...NAVY);

    doc.text(
      `Page ${page} of ${pageCount}`,
      pageWidth - margin,
      pageHeight - 10,
      { align: 'right' }
    );
  }

  doc.save(buildTimetableFilename(meta));
}

'use client';

import { Avatar } from '@/components/ui/Avatar';
import type { User } from '@/types';

interface TeacherAttributionProps {
  teacher?: User;
  secondaryTeachers?: User[];
  compact?: boolean;
}

export function TeacherAttribution({ teacher, secondaryTeachers = [], compact = false }: TeacherAttributionProps) {
  if (!teacher && secondaryTeachers.length === 0) return null;

  const teachers = [teacher, ...secondaryTeachers].filter((value): value is User => Boolean(value));

  return (
    <div className="mt-2 flex min-w-0 items-center gap-2">
      <div className="flex shrink-0 -space-x-2">
        {teachers.slice(0, 3).map((assignedTeacher) => (
          <Avatar
            key={assignedTeacher.user_uuid}
            src={assignedTeacher.profile_image_url}
            firstName={assignedTeacher.first_name}
            lastName={assignedTeacher.last_name}
            offsetX={assignedTeacher.image_offset_x}
            offsetY={assignedTeacher.image_offset_y}
            size={compact ? 'xs' : 'sm'}
            className="ring-2 ring-[var(--card)]"
          />
        ))}
      </div>
      <span className="truncate text-xs text-on-surface-variant">
        {teacher ? `${teacher.first_name} ${teacher.last_name}` : 'Assigned teacher'}
        {secondaryTeachers.length > 0 && ` + ${secondaryTeachers.length} assistant${secondaryTeachers.length === 1 ? '' : 's'}`}
      </span>
    </div>
  );
}

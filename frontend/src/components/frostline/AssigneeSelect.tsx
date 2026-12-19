import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { ADMINISTRATORS } from "@/config/administrators";

const NONE = "__unassigned__";

export function AssigneeSelect({
  value,
  onChange,
  id,
  disabled,
  className,
}: {
  value: string | null;
  onChange: (value: string | null) => void;
  id?: string;
  disabled?: boolean;
  className?: string;
}) {
  const known = !value || ADMINISTRATORS.some((a) => a.id === value);
  return (
    <Select
      value={value ?? NONE}
      onValueChange={(next) => onChange(next === NONE ? null : next)}
      {...(disabled ? { disabled } : {})}
    >
      <SelectTrigger {...(id ? { id } : {})} className={className} aria-label="Assigned to">
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        <SelectItem value={NONE}>Unassigned</SelectItem>
        {!known && value && <SelectItem value={value}>{value}</SelectItem>}
        {ADMINISTRATORS.map((admin) => (
          <SelectItem key={admin.id} value={admin.id}>
            {admin.name} · {admin.team}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}

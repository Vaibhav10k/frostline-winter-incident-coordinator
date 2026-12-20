import { Loader2 } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { AssigneeSelect } from "@/components/frostline/AssigneeSelect";
import { errorMessage } from "@/components/frostline/states";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { statusAfterAssigning, statusOptionsFor, validateIncidentChange } from "@/lib/incident-rules";
import { PRIORITY_LABELS, STATUS_LABELS } from "@/lib/labels";
import {
  PRIORITY_LEVELS,
  type Incident,
  type PriorityLevel,
  type Status,
  type UpdateIncidentPayload,
} from "@/services";
import { useUpdateIncident } from "@/services/queries";

export function ManagePanel({ incident }: { incident: Incident }) {
  const update = useUpdateIncident();
  const [assignedTo, setAssignedTo] = useState(incident.assigned_to);
  const [status, setStatus] = useState<Status>(incident.status);
  const [note, setNote] = useState(incident.resolution_note ?? "");
  const [formError, setFormError] = useState<string | null>(null);

  const dirty =
    assignedTo !== incident.assigned_to ||
    status !== incident.status ||
    (status === "RESOLVED" && note.trim() !== (incident.resolution_note ?? ""));

  function save() {
    const problem = validateIncidentChange({ status, assignedTo, resolutionNote: note });
    setFormError(problem);
    if (problem) return;

    const payload: UpdateIncidentPayload = {};
    if (status !== incident.status) payload.status = status;
    if (assignedTo !== incident.assigned_to) payload.assignee = assignedTo;
    if (status === "RESOLVED") payload.resolution_note = note.trim();

    update.mutate(
      { incidentId: incident.id, payload },
      {
        onSuccess: () => toast.success("Incident updated"),
        onError: (error) => setFormError(errorMessage(error)),
      },
    );
  }

  return (
    <section className="panel p-5" aria-labelledby="manage-heading">
      <h2 id="manage-heading" className="text-base font-semibold">
        Assignment and status
      </h2>
      <div className="mt-4 space-y-4">
        <div className="space-y-2">
          <Label htmlFor="assignee">Assigned to</Label>
          <AssigneeSelect
            id="assignee"
            value={assignedTo}
            onChange={(next) => {
              setAssignedTo(next);
              setStatus((current) => statusAfterAssigning(current, next));
              setFormError(null);
            }}
            className="w-full"
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="status">Status</Label>
          <Select
            value={status}
            onValueChange={(next) => {
              setStatus(next as Status);
              setFormError(null);
            }}
          >
            <SelectTrigger id="status" className="w-full">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {statusOptionsFor(status).map((s) => (
                <SelectItem key={s} value={s}>
                  {STATUS_LABELS[s]}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        {status === "RESOLVED" && (
          <div className="space-y-2">
            <Label htmlFor="resolution-note">Resolution note</Label>
            <Textarea
              id="resolution-note"
              rows={4}
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="What was done, and how it was checked."
            />
          </div>
        )}
        {formError && (
          <p role="alert" className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive">
            {formError}
          </p>
        )}
        <Button className="w-full" onClick={save} disabled={!dirty || update.isPending}>
          {update.isPending && <Loader2 className="animate-spin" />}
          {update.isPending ? "Saving" : "Save changes"}
        </Button>
      </div>

      <div className="mt-5 border-t border-border pt-4">
        <PriorityOverrideDialog incident={incident} />
      </div>
    </section>
  );
}

function PriorityOverrideDialog({ incident }: { incident: Incident }) {
  const update = useUpdateIncident();
  const [open, setOpen] = useState(false);
  const [level, setLevel] = useState<PriorityLevel>(incident.priority);
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);

  function submit() {
    if (!reason.trim()) {
      setError("Give a reason so others understand the change.");
      return;
    }
    update.mutate(
      {
        incidentId: incident.id,
        payload: { priority_override: { level, reason: reason.trim() } },
      },
      {
        onSuccess: () => {
          toast.success(`Priority set to ${PRIORITY_LABELS[level].toLowerCase()}`);
          setOpen(false);
          setReason("");
          setError(null);
        },
        onError: (err) => setError(errorMessage(err)),
      },
    );
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="outline" size="sm" className="w-full">
          Override priority
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Override priority</DialogTitle>
          <DialogDescription>
            Replaces the calculated priority for this incident. The reason is recorded.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="override-level">New priority</Label>
            <Select value={level} onValueChange={(next) => setLevel(next as PriorityLevel)}>
              <SelectTrigger id="override-level" className="w-full">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {PRIORITY_LEVELS.map((l) => (
                  <SelectItem key={l} value={l}>
                    {PRIORITY_LABELS[l]}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-2">
            <Label htmlFor="override-reason">Reason</Label>
            <Textarea
              id="override-reason"
              rows={3}
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="Administrator identified an immediate safety concern."
            />
          </div>
          {error && (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          )}
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => setOpen(false)}>
            Cancel
          </Button>
          <Button onClick={submit} disabled={update.isPending}>
            {update.isPending && <Loader2 className="animate-spin" />}
            Apply override
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
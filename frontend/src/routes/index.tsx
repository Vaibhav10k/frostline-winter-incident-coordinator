import { createFileRoute, Link } from "@tanstack/react-router";
import { CheckCircle2, Loader2, MapPin, ShieldCheck, Sparkles } from "lucide-react";
import { useState, type FormEvent } from "react";

import { CategoryLabel, PriorityBadge } from "@/components/frostline/badges";
import { Logo } from "@/components/frostline/Logo";
import { MockBanner } from "@/components/frostline/MockBanner";
import { errorMessage } from "@/components/frostline/states";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { CAMPUS_BUILDINGS } from "@/config/campus";
import { formatLocation } from "@/lib/labels";
import { useCreateIncident } from "@/services/queries";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "Report a winter incident — Frostline" },
      {
        name: "description",
        content:
          "Tell campus operations about ice, snow, heating, water or power problems. Frostline routes your report to the right team.",
      },
      { property: "og:title", content: "Report a winter incident — Frostline" },
      {
        property: "og:description",
        content: "Report ice, snow, heating, water or power problems on campus in under a minute.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: ReportPage,
});

const STEPS = [
  { icon: Sparkles, title: "We read your report", text: "Frostline works out what the problem is and where." },
  { icon: ShieldCheck, title: "It gets a priority", text: "Safety risks and outages go to the front of the queue." },
  { icon: MapPin, title: "A team is sent", text: "Campus operations assign it and track it until it is fixed." },
];

function ReportPage() {
  const create = useCreateIncident();
  const [description, setDescription] = useState("");
  const [building, setBuilding] = useState("");
  const [room, setRoom] = useState("");
  const [errors, setErrors] = useState<{ description?: string; building?: string }>({});

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const next: typeof errors = {};
    if (!description.trim()) next.description = "Please describe the problem.";
    if (!building.trim()) next.building = "Please tell us which building or area.";
    setErrors(next);
    if (Object.keys(next).length > 0) return;
    const locationText = room.trim() ? `${building.trim()}, ${room.trim()}` : building.trim();
    const rawText = `Location: ${locationText}\n\n${description.trim()}`;
    create.mutate({
      raw_text: rawText,
      reporter_name: null,
      reporter_contact: null,
      use_ai_extraction: true,
    });
  }

  function reset() {
    setDescription("");
    setBuilding("");
    setRoom("");
    setErrors({});
    create.reset();
  }

  const created = create.data;

  return (
    <div className="min-h-screen bg-background">
      <MockBanner />
      <header className="border-b border-border bg-card">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <Logo />
          <Button asChild variant="outline" size="sm">
            <Link to="/dashboard">Administrator view</Link>
          </Button>
        </div>
      </header>

      <main className="mx-auto grid max-w-6xl gap-8 px-4 py-8 sm:px-6 lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)] lg:gap-12 lg:py-14">
        <section className="bg-frost-gradient rounded-2xl p-6 text-primary-foreground sm:p-8 lg:sticky lg:top-8 lg:self-start">
          <p className="text-xs font-medium tracking-widest text-frost uppercase">
            Campus winter incidents
          </p>
          <h1 className="mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">
            Spotted a winter problem on campus?
          </h1>
          <p className="mt-3 text-sm/6 opacity-85">
            Icy steps, no heating, a burst pipe, a power cut. Describe it in your own words and
            campus operations will take it from there.
          </p>
          <ol className="mt-8 space-y-5">
            {STEPS.map((step) => (
              <li key={step.title} className="grid grid-cols-[auto_minmax(0,1fr)] gap-3">
                <span className="flex size-9 items-center justify-center rounded-lg bg-primary-foreground/12">
                  <step.icon className="size-4 text-frost" />
                </span>
                <div>
                  <p className="text-sm font-semibold">{step.title}</p>
                  <p className="text-sm opacity-80">{step.text}</p>
                </div>
              </li>
            ))}
          </ol>
          <p className="mt-8 border-t border-primary-foreground/15 pt-4 text-xs opacity-75">
            In an emergency or if someone is hurt, call campus security first.
          </p>
        </section>

        <section className="panel p-6 sm:p-8">
          {created ? (
            <div role="status">
              <span className="flex size-12 items-center justify-center rounded-full bg-status-resolved/12 text-status-resolved">
                <CheckCircle2 className="size-6" />
              </span>
              <h2 className="mt-4 text-2xl font-semibold">Report received</h2>
              <p className="mt-1 text-sm text-muted-foreground">
                Thank you. Keep this reference in case you need to follow up.
              </p>
              <dl className="mt-6 divide-y divide-border rounded-lg border border-border text-sm">
                <div className="flex items-center justify-between gap-4 px-4 py-3">
                  <dt className="text-muted-foreground">Reference</dt>
                  <dd className="font-mono font-medium">{created.id}</dd>
                </div>
                <div className="flex items-center justify-between gap-4 px-4 py-3">
                  <dt className="text-muted-foreground">Recorded as</dt>
                  <dd className="min-w-0 text-right font-medium">{created.title}</dd>
                </div>
                <div className="flex items-center justify-between gap-4 px-4 py-3">
                  <dt className="text-muted-foreground">Category</dt>
                  <dd>
                    <CategoryLabel category={created.category} />
                  </dd>
                </div>
                <div className="flex items-center justify-between gap-4 px-4 py-3">
                  <dt className="text-muted-foreground">Location</dt>
                  <dd className="min-w-0 text-right">{created.location}</dd>
                </div>
                <div className="flex items-center justify-between gap-4 px-4 py-3">
                  <dt className="text-muted-foreground">Priority</dt>
                  <dd>
                    <PriorityBadge level={created.priority} />
                  </dd>
                </div>
              </dl>
              {created.possible_duplicates.length > 0 && (
                <p className="mt-4 rounded-lg bg-accent px-4 py-3 text-sm text-accent-foreground">
                  Others have reported something similar here. Your report is still recorded and
                  helps the team judge how serious it is.
                </p>
              )}
              <Button className="mt-6" onClick={reset}>
                Report another problem
              </Button>
            </div>
          ) : (
            <form onSubmit={handleSubmit} noValidate className="space-y-5">
              <div>
                <h2 className="text-2xl font-semibold">Report an incident</h2>
                <p className="mt-1 text-sm text-muted-foreground">Takes less than a minute.</p>
              </div>

              <div className="space-y-2">
                <Label htmlFor="description">What is the problem?</Label>
                <Textarea
                  id="description"
                  rows={6}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="For example: The steps outside the library main entrance are covered in ice and someone has already slipped."
                  aria-invalid={Boolean(errors.description)}
                  aria-describedby={errors.description ? "description-error" : undefined}
                />
                {errors.description && (
                  <p id="description-error" className="text-sm text-destructive">
                    {errors.description}
                  </p>
                )}
              </div>

              <div className="grid gap-5 sm:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="building">Building or area</Label>
                  <Input
                    id="building"
                    list="campus-buildings"
                    value={building}
                    onChange={(e) => setBuilding(e.target.value)}
                    placeholder="Hartwell Library"
                    aria-invalid={Boolean(errors.building)}
                    aria-describedby={errors.building ? "building-error" : undefined}
                  />
                  <datalist id="campus-buildings">
                    {CAMPUS_BUILDINGS.map((name) => (
                      <option key={name} value={name} />
                    ))}
                  </datalist>
                  {errors.building && (
                    <p id="building-error" className="text-sm text-destructive">
                      {errors.building}
                    </p>
                  )}
                </div>
                <div className="space-y-2">
                  <Label htmlFor="room">
                    Room or spot <span className="font-normal text-muted-foreground">(optional)</span>
                  </Label>
                  <Input
                    id="room"
                    value={room}
                    onChange={(e) => setRoom(e.target.value)}
                    placeholder="Main entrance steps"
                  />
                </div>
              </div>

              {create.isError && (
                <p role="alert" className="rounded-lg bg-destructive/10 px-4 py-3 text-sm text-destructive">
                  {errorMessage(create.error)}
                </p>
              )}

              <Button type="submit" size="lg" className="w-full sm:w-auto" disabled={create.isPending}>
                {create.isPending && <Loader2 className="animate-spin" />}
                {create.isPending ? "Sending report" : "Send report"}
              </Button>
            </form>
          )}
        </section>
      </main>
    </div>
  );
}

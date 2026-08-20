import { QueryBuilder } from "../components/QueryBuilder";

export function ScannerPage() {
  return (
    <div className="space-y-3">
      <h1 className="text-[11px] uppercase tracking-[0.22em] text-gold">Scanner query builder</h1>
      <p className="text-xs text-slate-500">
        Conditions are validated structured fields. Arbitrary code is never executed.
      </p>
      <QueryBuilder />
    </div>
  );
}

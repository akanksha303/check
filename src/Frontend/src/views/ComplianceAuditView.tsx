import { AuditLogEntry } from "../types/api";

interface ComplianceAuditViewProps {
  selectedClientId: string;
  auditLogs: AuditLogEntry[];
}

export function ComplianceAuditView({ selectedClientId, auditLogs }: ComplianceAuditViewProps) {
  return (
    <section className="bg-white border border-slate-200 rounded-xl p-5 space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="text-base font-semibold">Compliance & Execution Audit Trail — {selectedClientId}</h2>
        <span className="text-xs font-mono text-slate-500">{auditLogs.length} events</span>
      </div>
      <div className="divide-y divide-slate-200 text-sm">
        {auditLogs.length === 0 ? (
          <p className="text-slate-500 py-4">No audit events recorded yet for {selectedClientId}.</p>
        ) : (
          auditLogs.map((log) => (
            <div key={log.audit_id} className="py-2.5 flex items-start justify-between gap-4">
              <div>
                <span className="font-mono text-xs px-2 py-0.5 rounded bg-slate-100 mr-2">
                  {log.event_type}
                </span>
                <span className="text-slate-800">{log.reason}</span>
              </div>
              <span className="text-xs font-mono text-slate-400 shrink-0">{log.actor}</span>
            </div>
          ))
        )}
      </div>
    </section>
  );
}
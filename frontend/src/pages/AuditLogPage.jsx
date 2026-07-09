import { useEffect, useState } from "react";
import { api } from "../api";
import styles from "./AuditLogPage.module.css";

const LIMIT_OPTIONS = [
  { label: "10",  value: "10" },
  { label: "50",  value: "50" },
  { label: "100", value: "100" },
  { label: "200", value: "200" },
  { label: "All", value: "all" },
];

export default function AuditLogPage() {
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [limit, setLimit] = useState("10");

  useEffect(() => {
    setLoading(true);
    setError("");
    const query = limit === "all" ? "/admin/audit-log" : `/admin/audit-log?limit=${limit}`;
    api
      .get(query)
      .then(setEntries)
      .catch(() => setError("Could not load audit log."))
      .finally(() => setLoading(false));
  }, [limit]);

  return (
    <section>
      <div className={styles.header}>
        <h2 className={styles.heading}>Audit Log</h2>
        <div className={styles.controls}>
          <label htmlFor="limit" className={styles.limitLabel}>Show</label>
          <select
            id="limit"
            value={limit}
            onChange={(e) => setLimit(e.target.value)}
            className={styles.limitSelect}
          >
            {LIMIT_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>
          <span className={styles.limitLabel}>entries</span>
        </div>
      </div>
      <p className={styles.note}>Privileged actions recorded server-side (SR-11).</p>

      {loading ? (
        <p className={styles.note}>Loading…</p>
      ) : error ? (
        <p role="alert" className={styles.error}>{error}</p>
      ) : entries.length === 0 ? (
        <p className={styles.note}>No audit log entries found.</p>
      ) : (
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th className={styles.cell}>Timestamp</th>
                <th className={styles.cell}>Performed By</th>
                <th className={styles.cell}>Action</th>
                <th className={styles.cell}>Target Type</th>
                <th className={styles.cell}>Action On</th>
              </tr>
            </thead>
            <tbody>
              {entries.map((e) => (
                <tr key={e.audit_id}>
                  <td className={styles.cell}>
                    {new Date(e.timestamp).toLocaleString()}
                  </td>
                  <td className={styles.cell}>{e.performed_by ?? "—"}</td>
                  <td className={styles.cell}>
                    <span className={styles.action}>{e.action}</span>
                  </td>
                  <td className={styles.cell}>{e.target_type ?? "—"}</td>
                  <td className={styles.cell}>{e.affected ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

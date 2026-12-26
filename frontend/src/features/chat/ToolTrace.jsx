import { Terminal, LoaderCircle, ChevronDown } from "lucide-react";
export default function Trace({ trace }) {
  return (
    <details className="trace">
      <summary>
        <Terminal size={15} />
        <span>{trace.name.replaceAll("_", " ")}</span>
        {trace.result === undefined ? (
          <LoaderCircle className="spin animate-spin" size={15} />
        ) : (
          <span className={trace.error ? "error" : "success"}>
            {trace.error ? "Rejected" : "Done"}
          </span>
        )}
        <ChevronDown size={14} />
      </summary>
      <pre>
        {JSON.stringify(
          { arguments: trace.args, result: trace.result },
          null,
          2,
        )}
      </pre>
    </details>
  );
}

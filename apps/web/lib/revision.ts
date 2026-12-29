// A periodic GET can finish after a newer POST response. Keep the accepted
// revision of the same project, including when the command palette is open.
export function newestProject(previous: unknown, incoming: unknown): unknown {
  if (
    previous &&
    incoming &&
    typeof previous === "object" &&
    typeof incoming === "object" &&
    "id" in previous &&
    "id" in incoming &&
    previous.id === incoming.id &&
    "revision" in previous &&
    "revision" in incoming &&
    typeof previous.revision === "number" &&
    typeof incoming.revision === "number" &&
    previous.revision > incoming.revision
  )
    return previous;
  return incoming;
}

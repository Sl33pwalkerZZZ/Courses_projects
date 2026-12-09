// Newer edits outrank an earlier success. Errors stay visible in the editor's
// existing alert, rather than being announced a second time by the status row.
export function studioSaveState({ busy, dirty, error, saved }) {
  if (busy) return 'saving'
  if (error) return 'error'
  if (dirty) return 'dirty'
  return saved ? 'saved' : 'clean'
}

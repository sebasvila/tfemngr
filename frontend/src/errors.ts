/**
 * Errors whose message is already translated for direct display.
 *
 * API errors keep their stable problem payload so the UI can translate the
 * problem code and field details at render time. Client-only failures use this
 * type so they are never mistaken for an untranslated server message.
 */
export class LocalizedError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "LocalizedError";
  }
}

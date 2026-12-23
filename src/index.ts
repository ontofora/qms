/** A greeting for `name`, upper case when `shout`; replace with the first real function. */
export function greet(name: string, { shout = false } = {}): string {
  const greeting = `Hello, ${name.trim() || "world"}.`;
  return shout ? greeting.toUpperCase() : greeting;
}

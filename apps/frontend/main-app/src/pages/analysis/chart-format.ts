const shortDay = new Intl.DateTimeFormat("es-ES", { day: "numeric", month: "short" })

/** "6 oct" for a `YYYY-MM-DD` (parsed as a local date). */
export function weekLabel(iso: string) {
  const [year, month, day] = iso.split("-").map(Number)
  return shortDay.format(new Date(year, month - 1, day))
}

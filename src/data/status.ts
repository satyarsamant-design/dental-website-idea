// Open/closed status in Indian time (IST). Shared by the emergency strip (client) and the self-check.
export type Hours = { open: number; close: number }[];

const fmt = (m: number) => {
  const h = Math.floor(m / 60), min = m % 60, ap = h >= 12 ? 'PM' : 'AM';
  return `${((h + 11) % 12) + 1}:${String(min).padStart(2, '0')} ${ap}`;
};
const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];

export function localNow(date = new Date()) {
  const p = Object.fromEntries(
    new Intl.DateTimeFormat('en-US', { timeZone: 'Asia/Kolkata', weekday: 'short', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' })
      .formatToParts(date).map((x) => [x.type, x.value]),
  );
  return { day: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(p.weekday), min: Number(p.hour) * 60 + Number(p.minute) };
}

export function status(hours: Hours, day: number, min: number) {
  const today = hours[day];
  if (min >= today.open && min < today.close) {
    const soon = today.close - min <= 60;
    return { state: soon ? 'closing' : 'open', text: `Open now until ${fmt(today.close)}` } as const;
  }
  // Next opening: later today, else the next day.
  const next = min < today.open ? { d: day, o: today.open } : { d: (day + 1) % 7, o: hours[(day + 1) % 7].open };
  const when = next.d === day ? 'today' : next.d === (day + 1) % 7 ? 'tomorrow' : DAYS[next.d];
  return { state: 'closed', text: `Closed now, we open ${when} at ${fmt(next.o)}` } as const;
}

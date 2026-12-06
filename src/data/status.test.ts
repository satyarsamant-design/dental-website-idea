// Self-check: node src/data/status.test.ts
import assert from 'node:assert/strict';
import { status } from './status.ts';
import { hours } from './practice.ts';
assert.equal(status(hours, 1, 9 * 60).text, 'Open now until 6:30 PM');
assert.equal(status(hours, 1, 18 * 60).state, 'closing');
assert.equal(status(hours, 1, 6 * 60).text, 'Closed now, we open today at 7:30 AM');
assert.equal(status(hours, 6, 16 * 60).text, 'Closed now, we open tomorrow at 9:00 AM');
assert.equal(status(hours, 0, 15 * 60).text, 'Closed now, we open tomorrow at 7:30 AM');
console.log('status ok');

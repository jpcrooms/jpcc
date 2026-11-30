const test = require('node:test');
const assert = require('node:assert/strict');
const { roomCalendarEventsForRange } = require('../assets/js/jpcc-events.js');

test('room calendars include assigned meetings and confirmed hires only', () => {
  const data = {
    clubs: [{ id: 'club', name: 'Example Club', events: [{
      id: 'monday', title: 'Meeting', frequency: 'weekly', weekdays: ['mon'],
      startDate: '2026-01-01', startTime: '18:30', endTime: '21:00', roomId: 'room-1'
    }] }],
    events: [
      { title: 'Small hall event', roomId: 'room-2', start: '2026-11-30T10:00:00', end: '2026-11-30T11:00:00' },
      { title: 'Unassigned', start: '2026-11-30T12:00:00', end: '2026-11-30T13:00:00' }
    ],
    bookings: ['confirmed', 'pending', 'cancelled'].map(status => ({
      id: status, status, roomId: 'room-1', title: 'Private customer name',
      email: 'private@example.test', extendedProps: { phone: 'private' },
      start: '2026-11-30T14:00:00', end: '2026-11-30T15:00:00'
    }))
  };
  const large = roomCalendarEventsForRange(data, '2026-11-30', '2026-12-01', 'room-1');
  assert.deepEqual(large.map(e => e.title), ['Private hire', 'Meeting']);
  assert.equal(large[1].extendedProps.clubName, 'Example Club');
  assert.equal(large[0].email, undefined);
  assert.equal(large[0].extendedProps, undefined);
  assert.equal(data.bookings[0].title, 'Private customer name');
  const small = roomCalendarEventsForRange(data, '2026-11-30', '2026-12-01', 'room-2');
  assert.deepEqual(small.map(e => e.title), ['Small hall event']);
});

test('overnight hires overlap the range but a hire ending at its start does not', () => {
  const data = { clubs: [], events: [], bookings: [
    { id: 'overnight', roomId: 'room-2', start: '2026-11-29T23:00:00', end: '2026-11-30T01:00:00' },
    { id: 'ended', roomId: 'room-2', start: '2026-11-29T22:00:00', end: '2026-11-30T00:00:00' }
  ] };
  assert.deepEqual(roomCalendarEventsForRange(data, '2026-11-30', '2026-12-01', 'room-2').map(e => e.id), ['overnight']);
});

test('current long-term club bookings occupy only their assigned rooms in future years', () => {
  const clubs = require('../data/clubs.json');
  const data = { clubs, events: [], bookings: [] };
  const large = roomCalendarEventsForRange(data, '2036-11-01', '2036-12-01', 'room-1');
  assert.deepEqual([...new Set(large.map(e => e.extendedProps.clubId))].sort(),
    ['8ball', 'murray-bridge-christadelphians']);
  assert.ok(large.every(e => e.end > e.start));
  assert.equal(roomCalendarEventsForRange(data, '2036-11-01', '2036-12-01', 'room-2').length, 0);
  for (const [room, club] of [['club-1', 'socgar'], ['club-2', 'vk5alm']]) {
    const meetings = roomCalendarEventsForRange(data, '2036-11-01', '2036-12-01', room);
    assert.ok(meetings.length > 0);
    assert.ok(meetings.every(e => e.extendedProps.clubId === club));
  }
});

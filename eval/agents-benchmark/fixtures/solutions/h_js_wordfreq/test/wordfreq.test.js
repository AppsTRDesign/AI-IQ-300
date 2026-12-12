'use strict';
const test = require('node:test');
const assert = require('node:assert');
const { topWords } = require('../wordfreq.js');

test('counts and orders', () => {
  assert.deepStrictEqual(topWords('b a c a b a', 2), [['a', 3], ['b', 2]]);
});

test('turkish lower-casing', () => {
  assert.deepStrictEqual(topWords('Işık IŞIK ışık', 1), [['ışık', 3]]);
});

test('empty', () => {
  assert.deepStrictEqual(topWords('', 3), []);
});

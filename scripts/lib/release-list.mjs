#!/usr/bin/env node
// Prints Uremot's list of released client versions, once its signature holds.
//
// Usage: release-list.mjs <list> <public key>
//
// The list's first line is a minisign signature over the BLAKE2b hash of the rest. The signature's trusted comment,
// signed too, names the file.

import crypto from 'node:crypto';
import fs from 'node:fs';

const NAME = 'release-list-v1.txt';
const MAX_BYTES = 1024 * 1024;

const [listFile, keyFile] = process.argv.slice(2);
try {
	console.log(JSON.stringify(open(fs.readFileSync(listFile), fs.readFileSync(keyFile, 'utf8'))));
} catch (error) {
	console.error(`ERROR: ${listFile} is not a list that Uremot signed: ${error.message}`);
	process.exit(1);
}

function open(bytes, keyText) {
	if (bytes.length > MAX_BYTES) throw new Error(`it is over ${MAX_BYTES} bytes`);
	const end = bytes.indexOf('\n');
	if (end < 0) throw new Error('it has no signature line');
	const [, signature, comment = '', global] = minisignLines(bytes.subarray(0, end).toString());
	const [, publicKey] = minisignLines(keyText);

	const key = Buffer.from(publicKey ?? '', 'base64');
	const signed = Buffer.from(signature ?? '', 'base64');
	if (key.length !== 42 || signed.length !== 74 || signed.toString('latin1', 0, 2) !== 'ED') {
		throw new Error('its first line is not a minisign signature');
	}
	if (!key.subarray(2, 10).equals(signed.subarray(2, 10))) throw new Error('another key signed it');

	const ed25519 = crypto.createPublicKey({
		key: { kty: 'OKP', crv: 'Ed25519', x: key.subarray(10).toString('base64url') },
		format: 'jwk'
	});
	const trusted = comment.replace(/^trusted comment: /, '');
	const body = bytes.subarray(end + 1);
	const hash = crypto.createHash('blake2b512').update(body).digest();
	const holds =
		crypto.verify(null, hash, ed25519, signed.subarray(10)) &&
		crypto.verify(null, Buffer.concat([signed.subarray(10), Buffer.from(trusted)]), ed25519, Buffer.from(global ?? '', 'base64'));
	if (!holds) throw new Error('its signature does not hold');
	if (!trusted.split('\t').includes(`file:${NAME}`)) throw new Error(`it was signed as "${trusted}", not as ${NAME}`);
	return JSON.parse(body.toString());
}

function minisignLines(base64) {
	return Buffer.from(base64, 'base64').toString().split('\n');
}

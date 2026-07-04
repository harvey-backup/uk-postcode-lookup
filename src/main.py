#!/usr/bin/env python3
"""
UK Postcode Lookup — Apify Actor
Validate and enrich UK postcodes using the free Postcodes.io API.
"""
import json
import sys
import urllib.request
import urllib.error
import urllib.parse
import logging

from apify import Actor

POSTCODES_API = 'https://api.postcodes.io'


def lookup_postcode(postcode):
    url = f'{POSTCODES_API}/postcodes/{urllib.parse.quote(postcode.strip().upper().replace(" ", ""))}'
    req = urllib.request.Request(url, headers={'User-Agent': 'HermesActor/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
            return data.get('result'), None
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None, 'Postcode not found'
        return None, f'HTTP {e.code}'
    except Exception as e:
        return None, str(e)


def bulk_lookup(postcodes):
    url = f'{POSTCODES_API}/postcodes'
    data = json.dumps({'postcodes': [p.strip().upper().replace(' ', '') for p in postcodes]}).encode()
    req = urllib.request.Request(url, data=data,
        headers={'User-Agent': 'HermesActor/1.0', 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read())
            return data.get('result', []), None
    except Exception as e:
        return None, str(e)


def lookup_outcode(outcode):
    url = f'{POSTCODES_API}/outcodes/{urllib.parse.quote(outcode.strip().upper())}'
    req = urllib.request.Request(url, headers={'User-Agent': 'HermesActor/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
            return data.get('result'), None
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None, 'Outcode not found'
        return None, str(e)


async def main():
    async with Actor:
        input_data = await Actor.get_input() or {}
        postcodes = input_data.get('postcodes', [])
        outcodes = input_data.get('outcodes', [])
        bulk = input_data.get('bulk', False)

        if not postcodes and not outcodes:
            await Actor.push_data({'error': 'Provide postcodes or outcodes'})
            return

        if bulk and len(postcodes) > 1:
            results, error = bulk_lookup(postcodes)
            if error:
                await Actor.push_data({'error': error})
            else:
                for r in results:
                    res = r.get('result')
                    if res:
                        await Actor.push_data({
                            'postcode': res.get('postcode', ''),
                            'valid': True,
                            'country': res.get('country', ''),
                            'region': res.get('region', ''),
                            'admin_district': res.get('admin_district', ''),
                            'parish': res.get('parish', ''),
                            'latitude': res.get('latitude'),
                            'longitude': res.get('longitude'),
                            'codes': res.get('codes', {}),
                        })
                    else:
                        q = r.get('query', '')
                        await Actor.push_data({'postcode': q, 'valid': False, 'error': 'Not found'})
        else:
            for pc in postcodes:
                result, error = lookup_postcode(pc)
                if error:
                    await Actor.push_data({'postcode': pc, 'valid': False, 'error': error})
                elif result:
                    await Actor.push_data({
                        'postcode': result.get('postcode', ''),
                        'valid': True,
                        'country': result.get('country', ''),
                        'region': result.get('region', ''),
                        'admin_district': result.get('admin_district', ''),
                        'parish': result.get('parish', ''),
                        'latitude': result.get('latitude'),
                        'longitude': result.get('longitude'),
                        'codes': result.get('codes', {}),
                    })

            for oc in outcodes:
                result, error = lookup_outcode(oc)
                if error:
                    await Actor.push_data({'outcode': oc, 'valid': False, 'error': error})
                elif result:
                    await Actor.push_data({
                        'outcode': result.get('outcode', ''),
                        'valid': True,
                        'country': result.get('country', ''),
                        'region': result.get('region', ''),
                        'admin_district': result.get('admin_district', ''),
                        'latitude': result.get('latitude'),
                        'longitude': result.get('longitude'),
                    })

        Actor.log.info('Done')

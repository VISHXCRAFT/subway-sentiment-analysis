import duckdb

con = duckdb.connect('data/subway_de.duckdb')

print('Total stores:', con.execute('SELECT COUNT(1) FROM stores').fetchone()[0])
print('States:', con.execute('SELECT COUNT(DISTINCT state) FROM stores').fetchone()[0])
print('Cities:', con.execute('SELECT COUNT(DISTINCT city) FROM stores').fetchone()[0])
print('With Maps CID:', con.execute(
    "SELECT COUNT(1) FROM stores WHERE maps_cid_url != ''"
).fetchone()[0])

print('\nStores per state:')
for row in con.execute(
    'SELECT state, COUNT(1) as n FROM stores GROUP BY state ORDER BY n DESC'
).fetchall():
    print(f'  {row[0]}: {row[1]}')

print('\nSample rows:')
for row in con.execute(
    'SELECT name, city, state, maps_cid_url FROM stores LIMIT 3'
).fetchall():
    print(' ', row)

print('\nStores WITHOUT Maps CID:')
for row in con.execute("""
    SELECT name, city, state, subway_url
    FROM stores
    WHERE maps_cid_url = ''
    ORDER BY state, city
""").fetchall():
    print(f'  {row[2]} | {row[1]} | {row[0]} | {row[3]}')

print('\nReviews collected so far:')
print('  Total reviews:', con.execute('SELECT COUNT(1) FROM reviews').fetchone()[0])
print('  Stores scraped successfully:', con.execute(
    "SELECT COUNT(DISTINCT store_id) FROM scrape_log WHERE status = 'success'"
).fetchone()[0])

print('\nScrape log summary:')
for row in con.execute("""
    SELECT status, COUNT(1) as n
    FROM scrape_log
    GROUP BY status
    ORDER BY n DESC
""").fetchall():
    print(f'  {row[0]}: {row[1]}')

print('\nLast 10 scrape attempts:')
for row in con.execute("""
    SELECT store_id, status, reviews_scraped, duration_seconds, attempted_at
    FROM scrape_log
    ORDER BY attempted_at DESC
    LIMIT 10
""").fetchall():
    print(f'  {row[4]} | {row[1]} | {row[2]} reviews | {row[3]}s')
    
con.close()
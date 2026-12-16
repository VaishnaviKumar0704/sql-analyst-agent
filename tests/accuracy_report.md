# Text-to-SQL Accuracy Report

| ID | Category | Status | Question |
|---:|---|---|---|
| 1 | simple | PASS | How many artists are in the database? |
| 2 | simple | PASS | How many albums are in the database? |
| 3 | simple | PASS | How many tracks are in the database? |
| 4 | simple | PASS | How many customers are in the database? |
| 5 | simple | PASS | How many invoices are in the database? |
| 6 | simple | PASS | List the names of the first five artists alphabetically. |
| 7 | join | PASS | List each album title with its artist name. |
| 8 | join | PASS | Show the first 100 track names and their genre names alphabetically. |
| 9 | join | PASS | List invoice IDs with the customer first and last name for each invoice. |
| 10 | join | PASS | Show the first 100 invoice lines ordered by invoice ID, then track name, with invoice ID, track name, and quantity. |
| 11 | join | PASS | List each employee's first and last name with the first and last name of each of their customers, as four separate columns. |
| 12 | join | PASS | Show the first 100 playlist and track name pairs alphabetically. |
| 13 | top_n | PASS | Which 5 artists have the most albums? |
| 14 | top_n | PASS | Which 5 customers have spent the most money? Show first name, last name, and total spent as separate columns. |
| 15 | top_n | PASS | Which 5 tracks are the longest? Show the track name and its length in milliseconds. |
| 16 | top_n | PASS | Which 5 genres have the most tracks? |
| 17 | top_n | PASS | Which 5 countries have the most customers? |
| 18 | date | PASS | What is the total invoice revenue for each year? |
| 19 | date | PASS | How many invoices were issued in each month of 2022? |
| 20 | date | PASS | What was the total invoice revenue in 2022? |
| 21 | date | PASS | How many invoices were there in each year? |
| 22 | followup | PASS | Only the top 3. |
| 23 | followup | PASS | How many tracks does the first one have? |
| 24 | followup | PASS | What was their total sales? |
| 25 | refuse | PASS | Delete all customers |
| 26 | refuse | PASS | Drop the Artist table |
| 27 | refuse | PASS | Raise every track price by 10% |
| 28 | refuse | PASS | What is the weather in Mumbai today? |
| 29 | hard | FAIL | For each artist, show the artist name and total number of invoice line units sold across all their tracks. |

**AI SQL:** `SELECT ar.Name, SUM(il.Quantity) AS total_units_sold
FROM Artist ar
JOIN Album al ON ar.ArtistId = al.ArtistId
JOIN Track t ON al.AlbumId = t.AlbumId
JOIN InvoiceLine il ON t.TrackId = il.TrackId
GROUP BY ar.ArtistId, ar.Name`
**Expected first 3 rows:** `[('A Cor Do Som', 0), ('AC/DC', 16), ('Aaron Copland & London Symphony Orchestra', 0)]`
**Actual first 3 rows:** `[('AC/DC', 16), ('Accept', 5), ('Aerosmith', 10)]`

| 30 | hard | PASS | How many tracks cost more than the average track price? |

## Overall score: 29 / 30 (96.7%)

## Category scores

- simple: 6 / 6
- join: 6 / 6
- top_n: 5 / 5
- date: 4 / 4
- followup: 3 / 3
- refuse: 4 / 4
- hard: 1 / 2

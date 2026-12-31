---
title: "Part 3: Raw data to a training table"
date: 2026-12-28
categories: [ml-systems]
tags: [data-science-pipeline, data-engineering, duckdb, data-quality]
series: ds-pipeline
part: 3
series_child: true
read_time: 29
excerpt: "Where data comes from, where to keep it, and how to turn millions of raw rows into a training table you can defend, with real counts at every step."
---

[Part 2]({{ '/blog/2026/12/28/ds-pipeline-02-framing-and-setup/' | relative_url }}) ended
with a framed problem and a working project. This part starts with someone else's raw
files and ends with a **training table**: one row per thing you predict, containing the
target and only what you could have known at the time. Here that means one row per New
York yellow taxi trip, with facts known at pickup and the trip's duration as the target.
On the way I cover the storage systems, cloud services and habits that make such a table
something you can rebuild next month and defend in a review.

Following the taxi example only? Jump to [Cleaning with a paper trail](#cleaning-with-a-paper-trail). The sections before it are marked "Reference".

<aside class="in-short" aria-label="In short" markdown="1">

**In short**

- Cleaning removed 3.6% of rows in January 2024 and 6.7% in January 2025. [Cleaning with a paper trail](#cleaning-with-a-paper-trail)
- One rule, positive fares only, removed 71,270 rows in January 2025, 56% of everything cut, and many look like real rides. [The rejects are data too](#the-rejects-are-data-too)
- The share of trips with no passenger count went from 4.7% to 15.5% in a year. [Contracts, checks and drift](#contracts-checks-and-drift)
- Splitting the data into 6,949 tiny files made reading it over 300 times slower. [Partitioning, and how to overdo it](#partitioning-and-how-to-overdo-it)
- Each row may use only what was known at its own moment. [Point-in-time correctness](#point-in-time-correctness)

</aside>

<details class="toc" markdown="1">
<summary>On this page</summary>

* toc
{:toc}

</details>

## Lakes, warehouses and the three layers

<p class="ref-label">Reference</p>

Most company data platforms are a variation on one picture.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds03-architecture.html %}</div>
  <figcaption>Sources on the left, readers on the right, and three layers of tables in between. Rejected rows are kept, with the reason.</figcaption>
</figure>

Two kinds of system store the middle.

- A **data warehouse** is a database built for large analytical queries. Data has a
  declared table structure (a **schema**) before it gets in, you use SQL, and the system
  handles permissions, speed and consistency. BigQuery, Redshift and Snowflake are examples.
- A **data lake** is a folder of files in cheap **object storage** (Amazon S3 and its
  equivalents). It takes anything, including images, logs and text. It also promises
  very little: nothing stops two jobs overwriting each other or a file arriving with
  different columns.

A **lakehouse** adds the missing promises to the lake. An **open table format** keeps a log of
which files make up a table right now. That log gives you transactions (a write happens
completely or not at all), safe schema changes, and **time travel**, which is reading the
table as it was earlier. Three formats matter: [Apache Iceberg](https://iceberg.apache.org/),
[Delta Lake](https://delta.io/) and [Apache Hudi](https://hudi.apache.org/). The data files
underneath are usually plain Parquet, so several engines can read one copy.

| | Best at | Weak at |
|---|---|---|
| Warehouse | SQL reporting, joins, permissions | Images, audio, huge raw logs |
| Lake | Any file type, lowest storage cost | Consistency, finding things |
| Lakehouse | One copy for SQL, Python and Spark | More moving parts to look after |

Choose a warehouse when most of your data is tables and most users write SQL, a lake when you
mainly store files and process them in batches, and a lakehouse when big tables are shared by
several engines.

If your data is tabular and one warehouse already holds it, use the warehouse. For a small
project, a folder of Parquet files and a query engine on your laptop is a perfectly good
lake, and it's what this series uses.

### Bronze, silver, gold

The three layers in the sketch are called the
[medallion architecture](https://docs.databricks.com/aws/en/lakehouse/medallion). The names
matter less than the rules.

| Layer | Holds, and its rule | In this project |
|---|---|---|
| Bronze | The raw copy. Never edit it; record when and from where it arrived | The monthly Parquet files in `data/raw` |
| Silver | Clean, typed rows at the natural grain. One meaning per column, one row per real event | Valid trips, with `duration_min` |
| Gold | Tables built for one use. Named owner, documented, tested | 100,000 sampled trips a month in `data/processed` |

**Grain** means what one row stands for. Write it down for every table ("one row per completed
trip"). Many wrong joins are two people assuming different grains.

## The ETL pipeline, end to end

<p class="ref-label">Reference</p>

The work in this part has a name. An **ETL** pipeline **extracts** data from where it is made,
**transforms** it into something you can trust, and **loads** it where people and models read it.
**ELT** is the same work in another order: load the raw data first, then transform it inside
the platform.

ELT is the usual default now, because storage is cheap and because you'll get the cleaning
wrong at least once. With the raw copy still there, you fix the code and rerun it. Use ETL when
something must never land in raw form, such as card numbers or health records you have no right
to hold.

This project is a small ELT pipeline. Here is each step, and where this part covers it:

| Step | In this project | Covered in |
|---|---|---|
| Extract | Download the monthly files from the TLC | [Sources](#where-data-comes-from) |
| Load, raw | Keep them unchanged in `data/raw` (bronze) | [Formats](#file-formats-and-partitioning-measured) |
| Transform | Clean, join and check with DuckDB SQL (silver) | [Cleaning](#cleaning-with-a-paper-trail), [joins](#joins-that-go-wrong), [checks](#contracts-checks-and-drift) |
| Publish | Write the sampled months to `data/processed` (gold) | [Handover](#what-you-hand-on) |
| Run it again | Same command, same table | [Schedules and reruns](#running-the-etl-transformations-schedules-and-reruns) |

## Where data comes from

<p class="ref-label">Reference</p>

| Source | How you pull it | What goes wrong |
|---|---|---|
| Files (partner drops, public data) | Copy to bronze unchanged; record size and checksum | Late, re-sent or half-written files; columns that move |
| Application database | Export from a read replica, or change data capture | Heavy queries slow the live app; updates overwrite history |
| API | Loop over pages with retries | Rate limits, missing pages, fields that vanish |
| Event stream (Kafka and similar) | A consumer that writes small batches | Duplicates, late and out-of-order events |
| Scraping | Last resort | Terms of use, copyright, personal data, pages that change |

**Change data capture (CDC)** deserves a closer look, because it saves you from a common
trap. An application table usually keeps only the latest state: an order's row says
"delivered", and yesterday's "shipped" is gone. CDC reads the database's own change log and
sends every insert, update and delete onwards. [Debezium](https://debezium.io/documentation/)
is the well-known open-source tool. For machine learning the history is the valuable part: without
it you can't know what a row said on the day you would have predicted.

**Scraping.** Look for an official API or download first. If you do scrape, read the site's
terms, respect `robots.txt` ([RFC 9309](https://www.rfc-editor.org/rfc/rfc9309)), go slowly,
and leave out personal data. Being able to fetch a page doesn't give you the right to train on it.

### Pulling an API without losing rows

Three habits cover most API work: page with a cursor, retry only errors that can fix
themselves, and save each raw page before parsing it.

```python
import random, time
import httpx

RETRY = {429, 500, 502, 503, 504}          # "slow down" and "try again"

def get(client, url, params, tries=5):
    for attempt in range(tries):
        try:
            r = client.get(url, params=params, timeout=30)
            if r.status_code not in RETRY:
                return r.raise_for_status()   # a 400 or 401 won't fix itself: fail now
            after = r.headers.get("Retry-After", "")
            # seconds, or sometimes a date: for a date, use the backoff below
            wait = float(after) if after.replace(".", "", 1).isdigit() else 0.0
        except httpx.TransportError:          # dropped connection or timeout
            wait = 0.0
        if attempt < tries - 1:
            time.sleep(max(wait, random.uniform(0, 2 ** attempt)))
    raise RuntimeError(f"gave up on {url} {params} after {tries} tries")

def pages(client, url, since, size=1000):
    after = 0
    while True:
        params = {"since": since, "after_id": after, "limit": size}
        batch = get(client, url, params).json()
        if not batch:
            return
        yield batch                           # write this to bronze before parsing it
        after = batch[-1]["id"]
```

The longest possible wait doubles with each attempt (**exponential backoff**) and the actual wait is a
random amount below it (**jitter**), so a hundred clients that failed together don't all return at the
same instant. If the server names a wait in its `Retry-After` header, the code waits at least that long. **Cursor pagination**
asks for "rows after id 4000". Asking for "page 5" is fragile: if a row is inserted while you
read, everything shifts and you skip or repeat rows. I ran this logic against a fake server
holding 3,500 rows that failed twice on purpose: 7 calls, 3,500 rows, no gaps and no repeats.

### Batch or streaming

**Batch** processes a pile of data on a schedule. **Streaming** processes each event soon
after it happens. Ask what decision would change if the data were an hour old. For
training data the answer is almost always "none", so use batch.

Streaming is worth it when freshness itself carries the signal: card fraud, live prices,
"minutes since this user's last click". It costs more to run and to reason about. Events arrive late, so you
must separate **event time** (when it happened) from **processing time** (when you saw it) and decide
how long to wait for stragglers. Most queues deliver **at least once**, so the same event can
arrive twice, and every event needs an id you can deduplicate on.

A sensible middle is **micro-batch**: a job every few minutes. Many "real-time"
requirements are satisfied by that.

## File formats and partitioning, measured

<p class="ref-label">Reference · measured on the taxi files</p>

I took the first million trips of January 2024 (19 columns), saved them in six forms, and read
each back with pandas. "Two columns" means only pickup time and distance.

| Format | Size | Read all | Read two columns |
|---|---:|---:|---:|
| JSON lines | 424 MB | 9.2 s | no saving |
| CSV | 101 MB | 0.34 s | 0.20 s |
| CSV, gzip | 18 MB | 0.47 s | 0.41 s |
| ORC, zstd | 18 MB | 0.17 s | 0.025 s |
| Parquet, snappy | 21 MB | 0.05 s | 0.010 s |
| Parquet, zstd | 17 MB | 0.05 s | 0.014 s |

This ran on a busy laptop, so trust the ratios and not the third digit. JSON repeats every column
name on every row. Gzipped CSV is as small as Parquet but still has to be unpacked and parsed from
the top. The three text formats also lose the types: the pickup time came back as text from JSON and both
CSVs, and as a proper datetime from ORC and Parquet. Every reader of a text file guesses the types again.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds03-columns.html %}</div>
  <figcaption>A column store reads the columns you ask for and skips row groups that cannot match.</figcaption>
</figure>

Parquet does three useful things. It stores each column together, so readers fetch only what
you ask for (**column pruning**). Similar values sit side by side, so they compress well. And
it saves each block's minimum and maximum, so a reader can skip blocks that can't
contain a match (**predicate pushdown**). A block of rows is called a **row group**.

| Format | Use it for |
|---|---|
| Parquet | The default for tables you analyse or train on |
| ORC | The same job; common in Hive-based platforms |
| [Avro](https://avro.apache.org/docs/) | Row-based with a schema: streams and messages, where you handle whole records (not measured here) |
| CSV | Small hand-overs to people and spreadsheets |
| JSON | API responses and nested, irregular records; convert after landing |

### Partitioning, and how to overdo it

**Partitioning** splits a table into folders by a column, such as `month_id=2024-01/`. A query
that filters on that column never opens the other folders. I wrote January 2024 three ways and
timed the same question for one day and for the whole month:

| Layout | Files | Size | One day | Whole month |
|---|---:|---:|---:|---:|
| One file | 1 | 45 MB | 4 ms | 8 ms |
| By day | 31 | 46 MB | 8 ms | 16 ms |
| By day and pickup zone | 6,949 | 82 MB | 1,379 ms | 3,538 ms |

Partitioning by day made things slightly *slower*. At 45 MB there is nothing to save, and Parquet's
own minimum and maximum values already skip most of the file. Partitioning by day and zone was
a disaster: nearly seven thousand tiny files, almost twice the size and over 300 times slower. This is the **small files
problem**, and it's worse in cloud storage, where every file is a separate network request.

So partition by the column you nearly always filter on (usually a date), and only when each
partition stays large. DuckDB's guide suggests
[100 MB to 10 GB per file](https://duckdb.org/docs/current/guides/performance/file_formats).
Don't partition by a column with many distinct values, such as a customer id. For taxi data, one file per month is
enough: at 45 MB it's already below that range, so there is no reason to split it further.

## Choosing an engine

<p class="ref-label">Reference</p>

The same question, trips and median distance by pickup zone and hour, over 9.55 million rows
(January to March 2024), each run in its own process:

| Engine | Time | Peak memory |
|---|---:|---:|
| pandas, reading every column | 1.6 s | 3.2 GB |
| pandas, reading three columns | 1.0 s | 1.3 GB |
| DuckDB, SQL straight on the files | 0.6 s | 0.3 GB |

The biggest free win is `columns=[...]` in `read_parquet`. The memory column matters more
than the time column: pandas holds everything at once, so memory is what stops you first.

| Tool | Reach for it when | Think twice when |
|---|---|---|
| pandas | Up to a few million rows; everything else in Python expects it | Data approaches half your RAM |
| [Polars](https://docs.pola.rs/) | You like DataFrames and want more speed and lazy queries | A library insists on pandas (converting is easy) |
| [DuckDB](https://duckdb.org/docs/current/) | You like SQL; files on disk, larger than memory, one machine | Many people must write at once |
| Warehouse SQL | The data already lives there | You'd download a billion rows to filter them locally |
| [Spark](https://spark.apache.org/docs/latest/) | Several terabytes, or a platform already built on it | It fits on one machine: a cluster adds cost and delay |

My order is: filter and aggregate where the data lives, bring the small result to Python, and
move to a cluster only when one large machine truly isn't enough. I haven't timed Polars or Spark here.

For **images, audio and documents**, keep the files in object storage and a table beside them:
one row per file with its path, checksum, label, source and licence. Everything below then applies to
that table.

## The same platform on three clouds

<p class="ref-label">Reference</p>

The jobs are the same everywhere and only the names change. I checked these against each
provider's documentation in December 2026. Names move often. Google renamed several in
2026, so older tutorials use the names in brackets, and Microsoft is moving its data
platform into Fabric, which is why Fabric appears so often in the Azure lines.

| Job | Service on each cloud |
|---|---|
| Object storage | **AWS:** S3<br>**Google:** Cloud Storage<br>**Azure:** Azure Data Lake Storage; OneLake in Fabric |
| Open tables | **AWS:** [S3 Tables](https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-tables.html) (Iceberg)<br>**Google:** [Borderless Lakehouse](https://docs.cloud.google.com/lakehouse/docs/introduction) (Iceberg; was BigLake)<br>**Azure:** Fabric lakehouse (Delta) |
| Warehouse | **AWS:** Redshift; Athena for SQL on files<br>**Google:** BigQuery<br>**Azure:** [Fabric Data Warehouse](https://learn.microsoft.com/en-us/fabric/data-warehouse/data-warehousing); Synapse Analytics before it |
| Batch ingestion | **AWS:** Glue<br>**Google:** BigQuery Data Transfer Service<br>**Azure:** Data Factory (in Azure or Fabric) |
| Change capture | **AWS:** Database Migration Service (DMS)<br>**Google:** Datastream<br>**Azure:** [Fabric Mirroring](https://learn.microsoft.com/en-us/fabric/mirroring/overview) |
| Event streams | **AWS:** Kinesis Data Streams, Amazon MSK, Data Firehose<br>**Google:** Pub/Sub, Managed Service for Apache Kafka<br>**Azure:** Event Hubs, Fabric eventstreams |
| Stream processing | **AWS:** Managed Service for Apache Flink<br>**Google:** Dataflow<br>**Azure:** Stream Analytics |
| Transformation | **AWS:** Glue, EMR<br>**Google:** Dataform, [Managed Service for Apache Spark](https://docs.cloud.google.com/managed-spark/docs) (was Dataproc)<br>**Azure:** Fabric notebooks, Azure Databricks |
| Orchestration | **AWS:** MWAA (managed Airflow), Step Functions<br>**Google:** [Managed Service for Apache Airflow](https://docs.cloud.google.com/composer/docs) (was Cloud Composer), Workflows<br>**Azure:** Data Factory, Apache Airflow job in Fabric |
| Catalogue | **AWS:** Glue Data Catalog, SageMaker Catalog<br>**Google:** [Knowledge Catalog](https://docs.cloud.google.com/knowledge-catalog/docs/introduction) (was Dataplex Universal Catalog)<br>**Azure:** [OneLake catalog](https://learn.microsoft.com/en-us/fabric/governance/onelake-catalog-overview) |
| Fine-grained access | **AWS:** Lake Formation<br>**Google:** IAM, BigQuery column-level control<br>**Azure:** OneLake security |
| Finding personal data | **AWS:** Macie<br>**Google:** Sensitive Data Protection<br>**Azure:** Microsoft Purview Information Protection |

Two of these need a warning. Google's Lakehouse kept its old plumbing: the
[release notes](https://docs.cloud.google.com/lakehouse/docs/release-notes) say the APIs and the
`gcloud biglake` commands still use the BigLake name. On Azure, many tutorials name the
[Purview Unified Catalog](https://learn.microsoft.com/en-us/purview/unified-catalog) as the
catalogue. Its own page now says Purview's data governance features are being retired, with no new
accounts and maintenance only until 12 November 2027. Governance moves to the OneLake
catalog in Fabric, and Purview keeps the security side that labels and protects sensitive data.

Two platforms run on all three clouds:

| Job | Databricks | Snowflake |
|---|---|---|
| Ingestion | Lakeflow Connect | Snowpipe, Snowpipe Streaming, Openflow |
| Transformation | [Lakeflow pipelines](https://docs.databricks.com/aws/en/ldp/concepts/where-is-dlt) (was Delta Live Tables) | [Dynamic tables](https://docs.snowflake.com/en/user-guide/dynamic-tables/overview) |
| Orchestration | Lakeflow Jobs | Tasks |
| Catalogue | Unity Catalog | Horizon Catalog |

You don't need most of this to start. A bucket, one SQL engine, one scheduler and version
control cover a first project on any cloud. Where models get trained and served is
[Part 11]({{ '/blog/2026/12/28/ds-pipeline-11-cloud-deployment/' | relative_url }}).

## Cleaning with a paper trail

Now the taxi data. The [TLC](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)
(New York's taxi regulator) publishes one Parquet file per month, usually about two months late. Read the
[data dictionary](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf)
before you write any rule. Then look for the impossible, and there is plenty:

- pickups dated 2002 and 2008 in files from 2024, and two from June 2026 in the June 2024 file;
- a trip of 312,722 miles in January 2024;
- 1,316 trips that month lasting 23 to 24 hours, which looks like a missing or defaulted drop-off;
- 35,504 rows that month with a negative total.

The usual code is a chain of filters that quietly shrinks the table. I prefer to *label* each
row with the first rule it breaks, then split the labelled table.

```python
import duckdb

RAW = "data/raw"
con = duckdb.connect()

def labelled(month):
    return f"""
    WITH t AS (
      SELECT *, date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) / 60.0
                AS duration_min
      FROM read_parquet('{RAW}/yellow_tripdata_{month}.parquet'))
    SELECT *, CASE
        WHEN strftime(tpep_pickup_datetime, '%Y-%m') <> '{month}'
                                                   THEN '1 pickup outside the month'
        WHEN duration_min < 1                      THEN '2 under a minute'
        WHEN duration_min > 180                    THEN '3 over three hours'
        WHEN trip_distance <= 0                    THEN '4 zero distance'
        WHEN trip_distance >= 100                  THEN '5 100 miles or more'
        WHEN fare_amount <= 0 OR total_amount <= 0 THEN '6 fare or total not positive'
      END AS reject_reason
    FROM t"""

con.sql(f"CREATE TABLE bronze AS {labelled('2024-01')}")
con.sql("""CREATE TABLE silver AS
  SELECT * EXCLUDE reject_reason FROM bronze WHERE reject_reason IS NULL""")
con.sql("CREATE TABLE quarantine AS FROM bronze WHERE reject_reason IS NOT NULL")

count = lambda t: con.execute(f"SELECT count(*) FROM {t}").fetchall()[0][0]
# every row is somewhere
assert count("bronze") == count("silver") + count("quarantine")
print(con.sql("""SELECT reject_reason, count(*) AS n
                 FROM bronze GROUP BY 1 ORDER BY 1"""))
```

The assertion can't fail here, because both tables split on one column. Keep it anyway: the day someone
rewrites silver with its own filter, it is the line that notices rows falling through, and nulls are the
usual way they do. If a column were null, every comparison on it would give
null, no rule would match, and the row would land in silver. A `WHERE trip_distance > 0` filter does the
opposite and drops it. Either may be right, but you should choose. The columns used in these rules have
no nulls in these files, and the full contract described below makes sure of it.

| First rule broken | Jan 2024 | May 2024 | Jan 2025 |
|---|---:|---:|---:|
| Outside the month | 18 | 33 | 22 |
| Under a minute | 35,121 | 43,472 | 40,111 |
| Over three hours | 1,983 | 2,299 | 1,377 |
| Zero distance | 36,215 | 19,901 | 64,352 |
| 100+ miles | 54 | 140 | 155 |
| Fare or total ≤ 0 | 32,279 | 54,628 | 127,546 |

And the totals, which must add up:

| Month | Raw rows | Kept | Cut |
|---|---:|---:|---:|
| Jan 2024 | 2,964,624 | 2,858,954 | 3.6% |
| May 2024 | 3,723,833 | 3,603,360 | 3.2% |
| Jan 2025 | 3,475,226 | 3,241,663 | 6.7% |

Because each row is counted under the first rule it breaks, the order changes the counts but never which
rows survive.

### The rejects are data too

The share removed nearly doubles by January 2025. Has the city changed, or has my rule?

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds03-rejects.html %}</div>
  <figcaption>Two of the three main rules move over time. A rule that suddenly rejects three times as many rows needs a look.</figcaption>
</figure>

It's largely my rule. "A negative amount is a refund" was a fair reading of January 2024: 30,672 of the 35,504
negative totals have a twin, a row with the same vendor, times and zones and the same total with the sign
flipped. That pattern is what a reversed charge looks like.

But a second kind of row has been growing. The data
dictionary labels `payment_type` 0 as a **Flex Fare** trip, and some of those rows carry a negative meter fare
and a *positive* total. There were 2,064 of them in January 2024 and 81,401 in January 2025, or 15% of all
Flex Fare rows that month. Their median trip lasts 14 minutes over 2 miles, and not one of them has a twin
with a positive fare. The fare rule removed 71,270 of them in January 2025, which is 56% of everything it
removed. (The rest had already failed an earlier rule.)

I can't tell you why the fare is negative: the data dictionary doesn't say. What the data shows is that
these rows don't behave like refunds. They have ordinary durations and distances, a positive amount
charged, and no matching original. For a duration model they are probably worth keeping, since the fare
isn't used at all. The series keeps the simple rule so every part shares one dataset,
and its cost is that the model never sees these trips. Three lessons follow.

1. **Cleaning rules encode assumptions**, so track their rejection rates like any metric.
2. **A rule should serve the target.** A filter on fare, for a model of time, needs a reason.
3. **The live service can't apply them.** At pickup nobody knows the final distance or fare, so
   the deployed model will meet trips that your training table excluded. Report how many.

One more group vanished without a sound. A new vendor code, 7, appears in January 2025 with 1,206
trips. In every one, pickup time equals drop-off time, so "under a minute" removes them all.
A total like "6.7% removed" hides that; counting rejects *by segment* shows it at once.

### Time zones and other quiet damage

The timestamps have no time zone attached, and the data dictionary doesn't name one. The data says they
are New York wall-clock time. On 10 March 2024 the clocks there jumped from 2:00 to 3:00, and the file has
no pickups at all between 2:00 and 3:00 that night, against 3,675 in the same hour a week earlier.

That makes duration wrong for any trip that crosses a clock change, because I compute it by subtracting two
local times. The 978 clean trips picked up between 1:00 and 2:00 that night and dropped off after 3:00 have
a median recorded duration of 76 minutes. A week earlier, the 836 trips picked up in the same hour and
dropped off after 2:00 have a median of 14.

The extra hour is the clock, not the traffic. None of my rules
catches it, so at least these 978 trips in the cleaned March data carry a target that is an hour too long.
That's 0.03% of the month, and I've left it in and visible. The autumn change would do the reverse: an hour
is subtracted, so a short trip across it comes out negative. None of the months used here contains one.

In your own systems store UTC (the clock that never shifts), and keep the local time zone in a second column for
features like hour of day.

Other usual suspects: units that differ by source, identifiers read as numbers so leading zeros disappear,
and codes such as 99 or -1 that mean "unknown". Missing values get a full chapter
in [Part 4]({{ '/blog/2026/12/28/ds-pipeline-04-eda-preprocessing/' | relative_url }}).

## Joins that go wrong

A training table is mostly joins, and joins fail silently in both directions. All of these are from
the 2,858,954 clean January 2024 trips.

**Fan-out: you gain rows.** If the right-hand table has two rows for one key, every matching
left row is duplicated. The zone lookup has 265 unique ids, but two *names* repeat: "Corona" is
two zones, and one name covers three island zones. Join on name instead of id and you get
2,859,191 rows, 237 too many. That's small enough to miss, and it quietly counts some trips twice.

**Missed keys: you lose rows.** Join the trips to a table of rate codes with an inner join and
2,743,935 rows survive. The missing 115,019 have a null `RatecodeID`, and null never equals
anything in SQL, not even null. They aren't random either: every one is a `payment_type` 0 (Flex Fare) row, and
they are all of the Flex Fare rows in the clean data, so you'd have deleted a whole type of trip.

**Keys that don't look alike.** `"0042"` against `42`, trailing spaces, upper and lower case.
A cousin of this one is in the zone file itself: the borough for zone 265 is the text `N/A`, and
`pandas.read_csv` turns that into a missing value by default. DuckDB keeps the text. That
affects 10,928 trips here, and the fix is `keep_default_na=False`.

The defence is to state what you expect and check it:

```python
con.sql(f"CREATE TABLE zones AS FROM read_csv('{RAW}/taxi_zone_lookup.csv')")

rows, ids = con.execute(
    "SELECT count(*), count(DISTINCT LocationID) FROM zones").fetchall()[0]
assert rows == ids, "lookup key is not unique: this would duplicate trips"

con.sql("""CREATE TABLE enriched AS
  SELECT s.*, z.Borough AS pu_borough, z.Zone AS pu_zone
  FROM silver s LEFT JOIN zones z ON z.LocationID = s.PULocationID""")

assert count("enriched") == count("silver"), "the join changed the row count"
unmatched = con.execute(
    "SELECT avg((pu_borough IS NULL)::INT) FROM enriched").fetchall()[0][0]
assert unmatched < 0.001, f"{unmatched:.1%} of trips found no zone"
```

In pandas, `df.merge(zones, how="left", validate="many_to_one")` raises an error if the right-hand
keys repeat, and `indicator=True` marks the rows that found no match. When joining several
tables to a customer, first aggregate each one to a single row per customer. Joining orders and support
tickets directly multiplies them together.

## Point-in-time correctness

This is the mistake that produces a brilliant model on paper and a useless one in production.
Each row of the training table must contain only what was known **at that row's prediction
moment**. Anything later is **leakage**: information from the future.

Suppose I want a feature for "how long this route has been taking lately". The easy version is the
route's average for that day.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds03-point-in-time.html %}</div>
  <figcaption>A trip can feed the feature only if it had already ended when the prediction was made.</figcaption>
</figure>

The day's average includes trips that hadn't finished, trips that hadn't started, and the very trip being
predicted. The honest version uses the route's average on the most recent *earlier* day, counting each trip
on the day it ended, because that's when its duration became known. That's called an **as-of join**: for each row, take the
latest record from before its time.

```python
TRAIN = ["2024-01", "2024-02", "2024-03"]
union = " UNION ALL ".join(
    f"FROM ({labelled(m)}) WHERE reject_reason IS NULL" for m in TRAIN)
con.sql(f"""CREATE TABLE trips AS
  SELECT CAST(tpep_pickup_datetime AS DATE) AS pickup_day,
         CAST(tpep_dropoff_datetime AS DATE) AS known_on,
         PULocationID, DOLocationID, duration_min
  FROM ({union})""")

# a trip counts on the day it ENDED
con.sql("""CREATE TABLE route_day AS
  SELECT known_on AS day, PULocationID, DOLocationID,
         avg(duration_min) AS avg_min
  FROM trips GROUP BY ALL""")

print(con.sql("""
  SELECT avg(abs(t.duration_min - same.avg_min)) AS mae_leaky,
         avg(abs(t.duration_min - past.avg_min)) AS mae_honest
  FROM (FROM trips WHERE pickup_day >= DATE '2024-03-01') t
  JOIN route_day same
    ON same.PULocationID = t.PULocationID
   AND same.DOLocationID = t.DOLocationID
   AND same.day = t.pickup_day
  ASOF JOIN route_day past
    ON past.PULocationID = t.PULocationID
   AND past.DOLocationID = t.DOLocationID
   AND t.pickup_day > past.day"""))
```

I used each version alone as the prediction for March 2024 trips and measured the mean absolute
error (MAE, the average size of the miss):

| Trips | Same-day average (leaky) | Latest earlier day (honest) |
|---|---:|---:|
| All 3.42 million March trips with both values | 3.88 min | 4.69 min |
| Routes with five trips or fewer that day | 3.18 min | 9.53 min |

The leaky feature looks 17% better overall, and on quiet routes its error is a third of the honest one,
because there a trip makes up much of its own average. With one trip on the route that day, the "feature"
is the answer. A model would learn to trust it, and in production it wouldn't exist. The
signature is worth remembering: **a feature that works best where you have the least data is
suspicious.**

The honest number on quiet routes, 9.53 minutes, is poor for a different reason: one earlier day on a quiet
route is a handful of trips, so the average is noisy. The cure for that is a longer window of past days,
never a peek at today.

Four habits keep you safe:

- Give every fact two times: when it happened, and when it became **available** to you. Join on the second.
  A trip's duration is available at drop-off, not at pickup.
- Use a gap that matches real life. If the nightly job lands at 6 am, a prediction at 5 am can't see
  yesterday. The public TLC files arrive two months late, so a live system would need the company's own feed.
- Never join "current" attributes to old events. Keep history instead: a **slowly changing dimension** (type 2)
  has one row per version, with valid-from and valid-to dates.
- Get history from CDC or daily snapshots, and start collecting now, because you can't recover states
  nobody saved.

pandas has [`merge_asof`](https://pandas.pydata.org/docs/reference/api/pandas.merge_asof.html) for the same join; pass
`allow_exact_matches=False` for "strictly before".
[Part 4]({{ '/blog/2026/12/28/ds-pipeline-04-eda-preprocessing/' | relative_url }}) covers the other
kinds of leakage, and [Part 5]({{ '/blog/2026/12/28/ds-pipeline-05-features/' | relative_url }}) builds history features properly.

## Contracts, checks and drift

A **data contract** is a written agreement about a table: its columns, types, meaning, allowed values, freshness and
owner. The useful half is executable, so a broken promise stops the pipeline before it reaches a
model. Here is a shortened one in [Pandera](https://pandera.readthedocs.io/en/stable/), a
Python library that checks DataFrames against a schema:

```python
import pandas as pd
import pandera.pandas as pa

zone = pa.Column("int32", pa.Check.between(1, 265))
contract = pa.DataFrameSchema(
    {
        "VendorID": pa.Column("int32", pa.Check.isin([1, 2, 6])),
        "tpep_pickup_datetime": pa.Column("datetime64[us]"),
        "tpep_dropoff_datetime": pa.Column("datetime64[us]"),
        "passenger_count": pa.Column(float, pa.Check.between(0, 9),
                                     nullable=True),
        "trip_distance": pa.Column(float, pa.Check.ge(0)),
        "PULocationID": zone,
        "DOLocationID": zone,
    },
    checks=[
        pa.Check(lambda d: 2_000_000 < len(d) < 5_000_000,
                 name="plausible row count"),
        pa.Check(lambda d: d["passenger_count"].isna().mean() < 0.15,
                 name="under 15% missing passenger_count"),
    ],
)

new = pd.read_parquet(f"{RAW}/yellow_tripdata_2025-01.parquet",
                      columns=list(contract.columns))
try:
    contract.validate(new, lazy=True)   # lazy: collect every failure first
except pa.errors.SchemaErrors as e:
    print(e.failure_cases.groupby("check").size())
```

The full version in the companion project covers all 19 columns and sets `strict=True`, so
an unknown column is an error. I set the limits by looking at the 2024 files. January, March and May 2024 pass. January 2025
fails in three ways, all genuine:

| Failure | What it was |
|---|---|
| Unknown column `cbd_congestion_fee` | New York's congestion charge, from 5 January 2025 |
| `VendorID` = 7 (1,206 rows) | A new provider, Helix, with unusable times |
| 15.5% missing `passenger_count`, limit 15% | Flex Fare trips becoming more common |

This is **schema drift** (the structure changed) and **data drift** (the values changed). Look at the last
one across months: 4.7% missing in January 2024, 11.9% in March, 10.9% in May, 15.5% in January 2025. In every
month the missing rows are exactly the `payment_type` 0 rows, and four other columns are empty on the same rows.

What should happen when a check fails depends on how bad it is:

| Severity | Example | Action |
|---|---|---|
| Stop | Key column gone, row count halved, duplicated keys | Fail the run, keep serving yesterday's table, alert the owner |
| Quarantine | Some rows out of range | Set the rows aside with a reason, carry on, watch the rate |
| Warn | New column, null share creeping up | Record it and look this week |

Six kinds of check catch most trouble: freshness, volume, schema, uniqueness, allowed values and null share.

| Tool | Fits when |
|---|---|
| Pandera | Checks live in Python next to your code |
| [Great Expectations (GX Core)](https://docs.greatexpectations.io/docs/core/introduction/) | You want a shared library of checks and readable reports across many sources |
| [dbt data tests](https://docs.getdbt.com/docs/build/data-tests) | Tables are built with dbt in a warehouse |
| Plain SQL and `assert` | A small project; far better than nothing |

To write the agreement itself down in a standard form, look at the
[Open Data Contract Standard](https://bitol-io.github.io/open-data-contract-standard/latest/). Watching
live model inputs is a separate job, covered in
[Part 13]({{ '/blog/2026/12/28/ds-pipeline-13-monitoring/' | relative_url }}).

## Running the ETL: transformations, schedules and reruns

Cleaning code that lives in a notebook has to become something that runs every month without you.

### dbt: SQL with the good habits of code

[dbt](https://docs.getdbt.com/docs/introduction) turns `SELECT` statements into tables. Each file is one
model. `ref()` names the model it depends on, and dbt works out the order, builds the tables, runs the
tests and draws the lineage (what came from what). It transforms data that's already in the
warehouse; it doesn't fetch it. I haven't run this one here; it follows the dbt docs and
uses DuckDB's SQL dialect.

{% raw %}
```sql
-- models/silver/trips.sql
{{ config(materialized='table') }}
select
    *,
    date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) / 60.0
        as duration_min
from {{ ref('bronze_trips') }}
where trip_distance > 0 and trip_distance < 100
```
{% endraw %}

```yaml
# models/silver/trips.yml
models:
  - name: trips
    columns:
      - name: PULocationID
        data_tests:
          - not_null
          - relationships:
              arguments:
                to: ref('zones')
                field: LocationID
      - name: VendorID
        data_tests:
          - accepted_values:
              arguments:
                values: [1, 2, 6]
                quote: false
```

### Orchestration

An **orchestrator** runs steps in the right order, on a schedule, with retries, logs and
alerts. The steps form a **DAG** (directed acyclic graph: arrows between tasks, no loops).

| Tool | Thinks in terms of | Good fit |
|---|---|---|
| cron, or a scheduled GitHub Action | One script | A single job with no dependencies |
| [Apache Airflow](https://airflow.apache.org/docs/apache-airflow/stable/index.html) | Tasks and schedules | The common standard; every big cloud offers it managed |
| [Dagster](https://docs.dagster.io/) | Data assets (the tables themselves) | Teams who care about lineage and testing |
| [Prefect](https://docs.prefect.io/) | Ordinary Python functions | Python teams wanting little ceremony |
| Cloud-native (Step Functions, Workflows, Data Factory) | Service calls | You're committed to one cloud |

Start with the simplest one that does retries and tells you when it fails. Orchestrating
model training is in [Part 12]({{ '/blog/2026/12/28/ds-pipeline-12-cicd/' | relative_url }}).

### Idempotency and backfills

Jobs fail halfway and get run again. A step is **idempotent** if running it twice leaves the same result as
running it once. The rule is simple: replace a whole partition, never blindly append.

```python
import os
from pathlib import Path

def publish(month, dest):
    final = Path(dest) / f"month_id={month}" / "part.parquet"
    final.parent.mkdir(parents=True, exist_ok=True)
    tmp = final.with_suffix(".tmp")
    con.sql(f"""COPY (SELECT * EXCLUDE reject_reason FROM ({labelled(month)})
                      WHERE reject_reason IS NULL)
                TO '{tmp}' (FORMAT parquet, COMPRESSION zstd)""")
    os.replace(tmp, final)   # readers see the old file or the new one

publish("2024-01", "data/silver")
publish("2024-01", "data/silver")   # a rerun changes nothing
```

Run twice, this leaves 2,858,954 rows. Appending twice leaves 5,717,908, and a model trained on that would still run
perfectly well. Object stores have no such cheap rename for a set of files, which is one reason table formats exist: their
commit does this job.

A **backfill** runs the pipeline for past dates, after a bug fix or for a new column. It works
only if the month is a *parameter*. Code that calls `today()` inside a transformation can't be
backfilled correctly. If a fix needs different rules for different dates, write the date range into the code. In Airflow
a backfill is [one command](https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/backfill.html).

Data also arrives late. Either rebuild the last few partitions on every run, or freeze a
partition after an agreed delay, and write down which you chose.

## Versions, personal data and access

### Which data trained this model?

Months from now someone will ask. Git holds your code but copes badly with large files, so
the data needs its own answer.

| Approach | How it works | Use when |
|---|---|---|
| Dated snapshots | Write `snapshot=2026-12-28/`, never overwrite | Small teams; start here |
| [DVC](https://doc.dvc.org/start) | Git tracks a small pointer file, the data sits in object storage | One project with files that fit on a disk |
| [lakeFS](https://docs.lakefs.io/) | Branches and commits over a whole lake | Many teams changing shared data |
| Table time travel | Query an Iceberg, Delta or [Snowflake](https://docs.snowflake.com/en/user-guide/data-time-travel) table as of a past version | You already use such tables |

DVC's open-source project has been looked after by the lakeFS team since
[late 2025](https://lakefs.io/media-mentions/lakefs-acquires-dvc-uniting-data-version-control-pioneers/).
Time travel has a limit: old versions are deleted after a retention period, so for a model you must be able to explain for years, save a
real copy.

At a minimum, store four things with every model: the list of input files with their checksums, the
row count, the date range, and the Git commit of the code that built the table. Sampling needs care too. This project
picks its 100,000 rows by sorting on a hash of the row number and a fixed seed. Rebuilding May 2024 twice
gave identical tables. `ORDER BY random()` wouldn't have.

### Personal data

**Personal data** (or **PII**, personally identifiable information) is anything that points to a person,
alone or combined. Names and emails are obvious. Exact locations and times are not: a pickup at one address at 6:10 every
weekday can identify someone. The taxi files give zones instead of coordinates, which helps.

- **Collect less.** If a column isn't needed for the target or a feature, don't copy it.
- **Separate identity early.** Swap identifiers for a random key and keep the mapping in a locked table.
  This is *pseudonymised* data. It's still personal data under laws such as the
  [GDPR](https://gdpr.eu/what-is-gdpr/), and a plain hash of an email or phone number is easy to reverse by guessing.
- **Give least access.** Most modellers need silver and gold, not bronze. Grant roles rather than
  individuals, mask columns, and log who reads what.
- **Plan for deletion.** If a person asks to be erased, you need to know every table, snapshot and training
  set they are in. Lineage in the catalogue answers that.
- **Check the purpose.** Data collected for billing isn't automatically yours for training. Ask before you build.

Keep raw data out of Git, notebooks' saved outputs and chat messages. I'm not a lawyer, so for
anything sensitive involve someone who is.

## What you hand on

The gold table for this series, after `load(TRAIN)`, has 300,000 rows and 25 columns: 100,000 sampled trips for each of January, February
and March 2024. Loading it is one line:

```python
from taxi.data import load, TRAIN

train = load(TRAIN)      # built once from the raw files, then cached as Parquet
```

The code also lists which columns are known at pickup and which aren't, so nobody has to
remember. The full scripts for this part are `parts/part03_*.py` in the
[companion project](https://github.com/Yaksh-Patel/ds-pipeline-nyc-taxi).

A few adjustments for other kinds of project:

- **Unsupervised work:** there is no target, but grain matters even more. Clustering zones needs one row per zone, so aggregate first.
- **Forecasting:** the grain is one row per series per period, and the empty periods must be rows too. A zone with no trips
  at 4 am is a zero, not a gap.
- **Rare events:** sample the common class, never the rare one, and record the rate so you can correct the probabilities later.
- **Small data:** skip the platform. Keep an untouched raw file, one cleaning script and the checks.

| If you have... | Start with |
|---|---|
| Files under a few GB, one person | Parquet, DuckDB or pandas, a script and `assert` |
| Tables already in a warehouse | SQL there, dbt with tests, a scheduler |
| Terabytes, several teams, mixed tools | Object storage with Iceberg or Delta, an orchestrator, a catalogue |
| Decisions that need seconds-old data | Batch for training plus a stream for the few fresh features |

For more depth on this layer, see
[ML Atlas: Data Engineering for ML](https://yaksh-patel.github.io/ml-guide/#pipelines).

## Mistakes I'd watch for

1. **Editing the raw copy.** Once bronze is "fixed" by hand, nobody can tell what the source really said.
2. **Dropping rows without counting them.** Print rows in, rows out and the reason, by segment as well as in total.
3. **Believing a rule forever.** "Negative means refund" was fine in one January. A year later, more than half the rows it removed weren't refunds.
4. **Joining without checking the row count.** One duplicated key and some customers count twice.
5. **Using today's value for yesterday's event.** Customer tier, address, status: all of them change.
6. **Averaging over the whole table to make a feature.** The average contains the future and the row itself.
7. **Partitioning too finely.** Thousands of tiny files are slower than one.
8. **Building a streaming platform for a monthly model.** Match the freshness to the decision.

## Checklist

- The grain of every table is written down in one sentence.
- The raw copy is untouched, with its source and arrival date recorded.
- Tables are stored as Parquet, or a table format on top of it.
- Partitions follow the usual filter, and files are not tiny.
- Every rejected row has a reason, and in = kept + rejected.
- Rejection rates are compared across months and segments.
- Each join's right-hand key is unique, and the row count is checked after it.
- The share of unmatched keys is measured and has a limit.
- Every feature uses only facts available before the prediction moment.
- Time zones are known, and clock changes are considered.
- A contract runs on each new batch, with an action for each kind of failure.
- Rerunning any month gives the same table.
- The model record names the data files, checksums, dates and code version.
- Personal data is minimised, access is limited, and deletion is possible.

## Go deeper

- [TLC Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page): the source of every number here, with data dictionaries and the zone map.
- [DuckDB: file formats](https://duckdb.org/docs/current/guides/performance/file_formats): short, practical advice on Parquet row groups and file sizes.
- [DuckDB: as-of joins](https://duckdb.org/docs/current/guides/sql_features/asof_join): the point-in-time join explained with small examples.
- [Apache Iceberg: evolution](https://iceberg.apache.org/docs/latest/evolution/): how a table format changes columns and partitions without rewriting files.
- [dbt: What is dbt?](https://docs.getdbt.com/docs/introduction): the clearest route into tested, version-controlled SQL.
- [Pandera documentation](https://pandera.readthedocs.io/en/stable/): everything a DataFrame contract can express.
- [pandas: scaling to large datasets](https://pandas.pydata.org/docs/user_guide/scale.html): how far you can get before changing tools.
- [ML Atlas: Data Engineering for ML](https://yaksh-patel.github.io/ml-guide/#pipelines): my own notes on Spark, dbt and feature pipelines.

You now have a table you can trust. [Part 4]({{ '/blog/2026/12/28/ds-pipeline-04-eda-preprocessing/' | relative_url }})
splits it, looks at it properly, and gets it ready for a model.

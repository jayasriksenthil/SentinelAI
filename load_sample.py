from pathlib import Path
import re
import pandas as pd
import sqlite3
Raw=Path("data/raw/HDFS_2k.log")
print(Raw.exists())
lines = Raw.read_text().splitlines()

rows=[]
skipped=0
for line in lines:
    parts=line.split(" ",5)
    if len(parts)!=6:
        skipped+=1
        continue
    date, time, pid, level, component, message = parts


    component = component.rstrip(":")
    match=re.search(r"blk_-?\d+",message)
    block_id=match.group() if match else None
    rows.append({"date":date,"time":time,"pid":pid,"level":level,"component":component,"message":message,"block_id":block_id})

print(len(rows),skipped)
print(rows[0]["block_id"])


df = pd.DataFrame(rows)
print(df.head())
print(df["level"].value_counts())
print(df["block_id"].nunique())
conn=sqlite3.connect("data/sentinelai.db")

df.to_sql("logs",conn,if_exists="replace",index=False)
print(pd.read_sql("SELECT COUNT(*) FROM logs",conn))
conn.close()

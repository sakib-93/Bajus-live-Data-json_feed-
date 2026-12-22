import json
import re
import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Compatible; BajusDataBot/1.0"
}
BAJUS_URL = "https://www.bajus.org/gold-price"
FALLBACK_SOURCES = [
    (
        "Al-Amin Jewellers",
        "https://www.alaminjewellers.com/gold-price/",
    ),
    (
        "The Daily Star",
        "https://www.thedailystar.net/business/economy/news",
    ),
    (
        "The Business Standard",
        "https://www.tbsnews.net/bangladesh",
    ),
    (
        "Prothom Alo",
        "https://en.prothomalo.com/business/local",
    ),
]


def parse_bajus():
  r = requests.get(BAJUS_URL, headers=HEADERS, timeout=20)
  r.raise_for_status()
  soup = BeautifulSoup(r.text, "html.parser")
  rates = {"gold": {}, "silver": {}}
  for row in soup.select("table tr"):
    cols = [c.get_text(" ", strip=True) for c in row.select("th, td")]
    if len(cols) >= 3:
      label = cols[0].lower()
      price = cols[-1]
      if "gold" in label:
        rates["gold"][cols[0]] = price
      elif "silver" in label:
        rates["silver"][cols[0]] = price
  if not rates["gold"]:
    raise ValueError("No gold rate rows parsed from BAJUS")
  return {
      "source": "BAJUS Official",
      "source_url": BAJUS_URL,
      "rates": rates,
  }


def parse_fallback():
  for name, url in FALLBACK_SOURCES:
    try:
      r = requests.get(url, headers=HEADERS, timeout=15)
      r.raise_for_status()
      soup = BeautifulSoup(r.text, "html.parser")
      text = soup.get_text(" ", strip=True)
      m = re.search(r"(\d{1,3}(,\d{3})*)\s*BDT", text)
      if m:
        return {
            "source": name,
            "source_url": url,
            "rates": {"gold": {"22-Carat": m.group(1)}},
            "excerpt": m.group(0),
        }
    except Exception:
      continue
  raise RuntimeError("All BAJUS and fallback news sources failed")


if __name__ == "__main__":
  try:
    payload = parse_bajus()
  except Exception as e:
    print(f"Primary source failed: {e}; trying news fallbacks...")
    payload = parse_fallback()

  import datetime

  now = datetime.datetime.now(datetime.timezone.utc)
  payload["updated_at"] = now.isoformat()

  with open(
      "bajus_latest.json", "w", encoding="utf-8"
  ) as f:  # Updated filename
    json.dump(payload, f, indent=2, ensure_ascii=False)
  print(
      f"Wrote bajus_latest.json from payload ['source']"
  )  # Updated output message

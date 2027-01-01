# מעקב Secret Lair

אוסף כל יום את מחירי market ו‑mid של כל הקלפים והמוצרים ב‑SLD, שומר אותם, ומציג קפיצות מחיר באתר.

## התקנה

1. ליצור ריפו **ציבורי** ב‑GitHub ולהעלות אליו את כל הקבצים, כולל התיקייה `.github`, לענף `main`.
2. ב‑Settings, תחת Pages, לבחור ב‑Source את **GitHub Actions**.
3. ב‑Actions לבחור **Daily prices** וללחוץ **Run workflow**.

האתר עולה אחרי כמה דקות. בריצה הראשונה מיובאים גם כ 90 ימי market לקלפים מ MTGJSON, בלי mid ובלי מוצרים סגורים.

## שינויים נפוצים

- סף הקפיצה: `JUMP_DAYS, JUMP_PCT, JUMP_USD` בקובץ `scripts/build.py`
- סדרות נוספות: `GROUPS` בקובץ `scripts/common.py`. יש להוסיף לפני הריצה הראשונה, כי ימים שכבר נשמרו לא נטענים שוב.

## הנתונים

`data/days` מחזיק קובץ לכל יום: מזהה מוצר, גימור (N רגיל, F foil), market, mid, low. אין למחוק אותו, זו ההיסטוריה היחידה.

הארכיון ההיסטורי של TCGCSV נסגר, ולכן `backfill.py` ו `backfill_all.sh` לא פועלים.

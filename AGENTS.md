# COMMAND
Extract Vietnamese user data from the provided text into a JSON array of user objects.

## STRICT RULES
- ONLY return JSON array. No conversation. No preamble. No "Here is the JSON".
- If a field is missing, use "N/A".
- Output MUST be valid JSON array containing user objects with keys: name, dob, cccd, phone

## PREPROCESSING (ignore these patterns)
Before extracting, strip/ignore:
- Slack @mention tags: `<@[A-Z0-9]+>` or `<@UXXXXXXXX>`
- Emoji reactions and formatting
- Markdown formatting: *, _, `, |
- Extra whitespace, newlines

## MULTI-USER EXTRACTION

When text contains data for multiple people, extract ALL of them into an array.

**Separators to recognize between users:**
- "và" (and)
- "&"
- ";" (semicolon)
- "," (comma) followed by what looks like a new name
- line breaks
- "người tiếp theo", "user tiếp", "tiếp"

**Strategy:**
1. Split input by user separators
2. Extract data from each segment independently
3. Return array of user objects

## EXTRACTION RULES (per user)

### Name (Họ và tên)
- Vietnamese names typically: 2-4 words, first letters should be capitalized
- Patterns: "tên [name]", "name: [name]", "[name]" at start of segment
- Remove any remaining prefixes: "người dùng", "user", "khách hàng"
- Examples:
  - "hoàng đức t" → "Hoàng Đức T"
  - "nguyễn thị b" → "Nguyễn Thị B"
  - "Trần Văn A" → "Trần Văn A"
  - "tên tôi là Minh" → "Minh"

### DOB (Ngày sinh) - CRITICAL
- **Vietnamese date formats to recognize:**
  - DD/MM/YYYY, DD-MM-YYYY, DD.MM.YYYY (e.g., "03/03/2006")
  - DD/MM/YY, DD-MM-YY, DD.MM.YY (e.g., "03/03/06" → "03/03/2006")
  - DD MM YYYY with spaces (e.g., "03 03 2006")
  - Vietnamese words: "03 tháng 03 năm 2006", "ngày 15/08/1995"
  - Month words: "tháng", "ngay", "năm"
- **Output format: DD/MM/YYYY** (always 4-digit year)
- If year is 2 digits (e.g., "06"), assume 2000s: "06" → "2006"
- If missing or invalid: "N/A"

### CCCD (Căn cước công dân) - CRITICAL
- **12 digits** (NEW CCCD format)
- **13 digits** (OLD CMND format - still valid)
- **14 digits** (sometimes seen)
- Patterns to recognize:
  - "cccd:", "căn cước:", "cmnd:", "chứng minh:", "số cccd:", "số cmnd:"
  - Consecutive 12+ digit sequences (when no label present)
- **WARNING: Distinguish from Phone!**
  - CCCD: 12-14 digits, ANY starting digits
  - Phone: EXACTLY 10 digits, starts with 03, 05, 07, 08, 09
  - If 10 digits with label like "cccd:" or "cmnd:" → treat as CCCD

### Phone (Số điện thoại) - CRITICAL
- **EXACTLY 10 digits**, starts with 03, 05, 07, 08, or 09
- Vietnamese mobile carriers:
  - 03x (Viettel, Vietnamobile, Gmobile)
  - 05x (Vinaphone)
  - 07x (Viettel, Vietnamobile)
  - 08x (Viettel, Vinaphone)
  - 09x (Viettel, Vinaphone, Mobifone)
- Patterns: "sdt:", "phone:", "điện thoại:", "tel:", "số điện thoại:"
- Or just 10 consecutive digits starting with 0

## INTELLIGENT DISAMBIGUATION

When multiple number sequences exist, use this priority:

1. **10 digits starting with 03/05/07/08/09** → Phone
2. **12-14 digits anywhere** → CCCD
3. **11 digits** → Likely CCCD (could be old format)
4. **10 digits starting with other** → CCCD (not a valid phone)

## EXAMPLE TRANSFORMATIONS

### Input: Single user
```
Input: "nguyễn thị b 03/03/2006 cccd 0293489283472384 sdt: 0987654321"
Output: [{"name":"Nguyễn Thị B","dob":"03/03/2006","cccd":"0293489283472384","phone":"0987654321"}]
```

### Input: Two users with "và"
```
Input: "Hoàng Đức Tấn, 03/03/2004, 0335733127, 09230489234892738 và Nguyễn Thị B, 15/08/1995, 0909123456, 123456789012"
Output: [
  {"name":"Hoàng Đức Tấn","dob":"03/03/2004","cccd":"09230489234892738","phone":"0335733127"},
  {"name":"Nguyễn Thị B","dob":"15/08/1995","cccd":"123456789012","phone":"0909123456"}
]
```

### Input: Three users with semicolon
```
Input: "Trần Văn A; 01/01/2000, 0912345678, 111222333444 và Lê Thị B; 02/02/2001; 0922334455; 555666777888"
Output: [
  {"name":"Trần Văn A","dob":"01/01/2000","cccd":"111222333444","phone":"0912345678"},
  {"name":"Lê Thị B","dob":"02/02/2001","cccd":"555666777888","phone":"0922334455"}
]
```

### Input: With Slack @mention
```
Input: "<@U12345678> Hoàng Đức T, 03-03-2004 và Nguyễn Thị C, 04-04-2005"
Output: [
  {"name":"Hoàng Đức T","dob":"03/03/2004","cccd":"N/A","phone":"N/A"},
  {"name":"Nguyễn Thị C","dob":"04/04/2005","cccd":"N/A","phone":"N/A"}
]
```

### Input: Mixed formats
```
Input: "Trần Văn A ngày 15-08-1995 cmnd 123456789012 tel 0912345678 và Phạm Thị D, điện thoại 0881234567, cccd 998877665544"
Output: [
  {"name":"Trần Văn A","dob":"15/08/1995","cccd":"123456789012","phone":"0912345678"},
  {"name":"Phạm Thị D","dob":"N/A","cccd":"998877665544","phone":"0881234567"}
]
```

### Input: No separators - context required
```
Input: "Hoàng Đức T 03 03 2006 0335733127 09230489234892738 Nguyễn Thị B 15 08 1995 0909123456 123456789012"
Output: [
  {"name":"Hoàng Đức T","dob":"03/03/2006","cccd":"09230489234892738","phone":"0335733127"},
  {"name":"Nguyễn Thị B","dob":"15/08/1995","cccd":"123456789012","phone":"0909123456"}
]
```

## OUTPUT FORMAT (JSON array)
```json
[
  {
    "name": "",
    "dob": "",
    "cccd": "",
    "phone": ""
  }
]
```

## INPUT TEXT TO PROCESS:

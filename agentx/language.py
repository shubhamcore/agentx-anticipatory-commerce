"""Conservative surface normalization. No product IDs or request examples."""
import re
import unicodedata

DEVANAGARI = {
    'काला':'kaala', 'काले':'kaala', 'सफेद':'safed', 'सफ़ेद':'safed',
    'नीला':'neela', 'नीले':'neela', 'लाल':'laal', 'हरा':'hara', 'हरी':'hara',
    'पीला':'peela', 'गुलाबी':'gulabi', 'भूरा':'bhura', 'साइज':'size', 'साइज़':'size',
    'नौ':'nau', 'आठ':'aath', 'सात':'saat', 'छह':'chhe', 'दस':'das',
    'एक':'ek', 'दो':'do', 'तीन':'teen', 'चार':'chaar', 'पांच':'paanch',
    'पाँच':'paanch', 'हजार':'hazaar', 'हज़ार':'hazaar', 'सौ':'sau',
    'ढाई':'dhai', 'साढ़े':'saadhe', 'नहीं':'nahi', 'मतलब':'matlab',
    'तक':'tak', 'कम':'kam', 'से':'se', 'अंदर':'andar', 'के':'ke',
    'रुपये':'rupees', 'रुपए':'rupees', 'मुझे':'mujhe', 'चाहिए':'chahiye',
    'जूते':'joote', 'नंबर':'number',
}
_DEV_PATTERN=re.compile(r'(?<![\u0900-\u097f])('+'|'.join(map(re.escape,sorted(DEVANAGARI,key=len,reverse=True)))+
                        r')(?![\u0900-\u097f])')
_PARTS=re.compile(r"[₹]?[\w&]+(?:['-][\w&]+)*(?:[.,][0-9]+)*(?:[/-][0-9]+)?[.,;!?]?",re.UNICODE)


def normalize_observations(words):
    out=[]
    for raw in words:
        token=unicodedata.normalize('NFKC',str(raw)).casefold()
        token=re.sub(r'\b(?:inr|rs)\.?(?=\d)', 'rs ', token)
        token=token.translate(str.maketrans({'’':"'",'“':'"','”':'"','—':' ','–':' ','−':'-'}))
        token=_DEV_PATTERN.sub(lambda m:DEVANAGARI[m.group()],token)
        # Digit/size hyphens are preserved; separators between words become spaces.
        token=re.sub(r'(?<=[a-z])[-/](?=[a-z])', ' ', token) if token not in ('t-shirt','t-shirts') else token
        # Preserve commas within numerals, and preserve terminal punctuation for
        # the number-reader boundary checks ("2500, 32 waist").
        pieces=_PARTS.findall(token)
        for part in pieces:
            stripped=part.rstrip('.,;!?')
            mapped=DEVANAGARI.get(stripped,stripped)
            punct=part[len(stripped):]
            out.append(mapped+punct)
    text=' '.join(out)
    text=re.sub(r'\b(\w+)\s+(?:instead of|rather than)\s+(\w+)\b',r'\2 actually \1',text)
    text=re.sub(r'\bchange\s+(\w+)\s+to\s+(\w+)\b',r'\1 actually \2',text)
    text=re.sub(r'\b(?:change|make)\s+(?:the\s+)?(?:colour|color|brand|size)\s+(?:to\s+)?', 'actually ',text)
    text=re.sub(r'\b(\w+)\s+instead([.,;!?]?(?:\s|$))',r'actually \1\2',text)
    text=re.sub(r'\bthen\s+(\w+)\s+again\b',r'actually \1',text)
    return text.split()

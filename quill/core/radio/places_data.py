"""The built-in gazetteer behind Browse by Place: countries and their cities.

Radio Browser has no city list -- its stations carry a country, sometimes a
state, and sometimes a latitude and longitude, and nothing in between. Browse
by Place therefore needs somewhere to stand, and this is it: a short, bundled
table of the world's larger cities with their coordinates, so that choosing
"Seattle" can ask the directory for stations within a radius of a point.

It is bundled rather than fetched, on purpose. A geocoding service would be a
second outbound host, a second consent, and a second thing that can be down or
can learn where somebody is looking. A table in the program is none of those,
and the places a radio listener asks for are overwhelmingly big places.

Coordinates are rounded to two decimals (about a kilometre), which is far finer
than the radius they are used with. Add a city by adding a line; the tests
check the table's shape, not its length.
"""

from __future__ import annotations

#: ISO 3166-1 alpha-2 -> (name to show, the name Radio Browser lists the country
#: under). The second is what ``rbcountry`` and its states need; it is not
#: always the first -- the directory says "The United States Of America".
COUNTRIES: dict[str, tuple[str, str]] = {
    "US": ("United States", "The United States Of America"),
    "CA": ("Canada", "Canada"),
    "MX": ("Mexico", "Mexico"),
    "GB": ("United Kingdom", "The United Kingdom Of Great Britain And Northern Ireland"),
    "IE": ("Ireland", "Ireland"),
    "FR": ("France", "France"),
    "DE": ("Germany", "Germany"),
    "ES": ("Spain", "Spain"),
    "PT": ("Portugal", "Portugal"),
    "IT": ("Italy", "Italy"),
    "NL": ("Netherlands", "The Netherlands"),
    "BE": ("Belgium", "Belgium"),
    "CH": ("Switzerland", "Switzerland"),
    "AT": ("Austria", "Austria"),
    "DK": ("Denmark", "Denmark"),
    "SE": ("Sweden", "Sweden"),
    "NO": ("Norway", "Norway"),
    "FI": ("Finland", "Finland"),
    "PL": ("Poland", "Poland"),
    "CZ": ("Czechia", "Czechia"),
    "HU": ("Hungary", "Hungary"),
    "RO": ("Romania", "Romania"),
    "GR": ("Greece", "Greece"),
    "TR": ("Turkey", "Türkiye"),
    "UA": ("Ukraine", "Ukraine"),
    "RU": ("Russia", "The Russian Federation"),
    "IL": ("Israel", "Israel"),
    "AE": ("United Arab Emirates", "The United Arab Emirates"),
    "EG": ("Egypt", "Egypt"),
    "ZA": ("South Africa", "South Africa"),
    "NG": ("Nigeria", "Nigeria"),
    "GH": ("Ghana", "Ghana"),
    "KE": ("Kenya", "Kenya"),
    "IN": ("India", "India"),
    "PK": ("Pakistan", "Pakistan"),
    "CN": ("China", "China"),
    "HK": ("Hong Kong", "Hong Kong"),
    "TW": ("Taiwan", "Taiwan, Republic Of China"),
    "JP": ("Japan", "Japan"),
    "KR": ("South Korea", "The Republic Of Korea"),
    "TH": ("Thailand", "Thailand"),
    "ID": ("Indonesia", "Indonesia"),
    "PH": ("Philippines", "The Philippines"),
    "SG": ("Singapore", "Singapore"),
    "AU": ("Australia", "Australia"),
    "NZ": ("New Zealand", "New Zealand"),
    "BR": ("Brazil", "Brazil"),
    "AR": ("Argentina", "Argentina"),
    "CL": ("Chile", "Chile"),
    "CO": ("Colombia", "Colombia"),
    "PE": ("Peru", "Peru"),
}

#: One city per line: ``ISO|name|region|latitude|longitude``. Region is the
#: state, province or similar, said after the name so two cities that share one
#: ("Portland, Oregon" and "Portland, Maine") never sound alike.
CITY_TABLE = """\
US|New York|New York|40.71|-74.01
US|Los Angeles|California|34.05|-118.24
US|Chicago|Illinois|41.88|-87.63
US|Houston|Texas|29.76|-95.37
US|Phoenix|Arizona|33.45|-112.07
US|Philadelphia|Pennsylvania|39.95|-75.17
US|San Antonio|Texas|29.42|-98.49
US|San Diego|California|32.72|-117.16
US|Dallas|Texas|32.78|-96.80
US|San Jose|California|37.34|-121.89
US|Austin|Texas|30.27|-97.74
US|Jacksonville|Florida|30.33|-81.66
US|San Francisco|California|37.77|-122.42
US|Columbus|Ohio|39.96|-82.99
US|Indianapolis|Indiana|39.77|-86.16
US|Seattle|Washington|47.61|-122.33
US|Denver|Colorado|39.74|-104.99
US|Washington|District of Columbia|38.91|-77.04
US|Boston|Massachusetts|42.36|-71.06
US|Nashville|Tennessee|36.16|-86.78
US|Detroit|Michigan|42.33|-83.05
US|Portland|Oregon|45.52|-122.68
US|Portland|Maine|43.66|-70.26
US|Las Vegas|Nevada|36.17|-115.14
US|Memphis|Tennessee|35.15|-90.05
US|Louisville|Kentucky|38.25|-85.76
US|Baltimore|Maryland|39.29|-76.61
US|Milwaukee|Wisconsin|43.04|-87.91
US|Albuquerque|New Mexico|35.08|-106.65
US|Tucson|Arizona|32.22|-110.97
US|Fresno|California|36.74|-119.79
US|Sacramento|California|38.58|-121.49
US|Kansas City|Missouri|39.10|-94.58
US|Atlanta|Georgia|33.75|-84.39
US|Miami|Florida|25.76|-80.19
US|Omaha|Nebraska|41.26|-95.93
US|Minneapolis|Minnesota|44.98|-93.27
US|New Orleans|Louisiana|29.95|-90.07
US|Cleveland|Ohio|41.50|-81.69
US|Tampa|Florida|27.95|-82.46
US|Pittsburgh|Pennsylvania|40.44|-80.00
US|Cincinnati|Ohio|39.10|-84.51
US|St. Louis|Missouri|38.63|-90.20
US|Salt Lake City|Utah|40.76|-111.89
US|Raleigh|North Carolina|35.78|-78.64
US|Charlotte|North Carolina|35.23|-80.84
US|Orlando|Florida|28.54|-81.38
US|Honolulu|Hawaii|21.31|-157.86
US|Anchorage|Alaska|61.22|-149.90
US|Oklahoma City|Oklahoma|35.47|-97.52
US|Birmingham|Alabama|33.52|-86.80
US|Richmond|Virginia|37.54|-77.44
US|Buffalo|New York|42.89|-78.88
US|Boise|Idaho|43.62|-116.20
US|Des Moines|Iowa|41.59|-93.62
US|Little Rock|Arkansas|34.75|-92.29
US|Charleston|South Carolina|32.78|-79.93
US|Providence|Rhode Island|41.82|-71.41
US|Burlington|Vermont|44.48|-73.21
US|Spokane|Washington|47.66|-117.43
US|Madison|Wisconsin|43.07|-89.40
CA|Toronto|Ontario|43.65|-79.38
CA|Montreal|Quebec|45.50|-73.57
CA|Vancouver|British Columbia|49.28|-123.12
CA|Calgary|Alberta|51.05|-114.07
CA|Edmonton|Alberta|53.55|-113.49
CA|Ottawa|Ontario|45.42|-75.70
CA|Winnipeg|Manitoba|49.90|-97.14
CA|Quebec City|Quebec|46.81|-71.21
CA|Halifax|Nova Scotia|44.65|-63.57
CA|Victoria|British Columbia|48.43|-123.37
CA|Saskatoon|Saskatchewan|52.13|-106.67
CA|St. John's|Newfoundland and Labrador|47.56|-52.71
MX|Mexico City||19.43|-99.13
MX|Guadalajara|Jalisco|20.67|-103.35
MX|Monterrey|Nuevo Leon|25.69|-100.32
MX|Puebla|Puebla|19.04|-98.21
MX|Tijuana|Baja California|32.51|-117.04
MX|Merida|Yucatan|20.97|-89.62
GB|London|England|51.51|-0.13
GB|Birmingham|England|52.49|-1.90
GB|Manchester|England|53.48|-2.24
GB|Liverpool|England|53.41|-2.98
GB|Leeds|England|53.80|-1.55
GB|Bristol|England|51.45|-2.59
GB|Newcastle|England|54.98|-1.62
GB|Sheffield|England|53.38|-1.47
GB|Edinburgh|Scotland|55.95|-3.19
GB|Glasgow|Scotland|55.86|-4.25
GB|Cardiff|Wales|51.48|-3.18
GB|Belfast|Northern Ireland|54.60|-5.93
IE|Dublin||53.35|-6.26
IE|Cork||51.90|-8.47
IE|Galway||53.27|-9.05
FR|Paris||48.86|2.35
FR|Marseille||43.30|5.37
FR|Lyon||45.76|4.84
FR|Toulouse||43.60|1.44
FR|Nice||43.70|7.27
FR|Nantes||47.22|-1.55
FR|Strasbourg||48.57|7.75
FR|Bordeaux||44.84|-0.58
FR|Lille||50.63|3.06
DE|Berlin||52.52|13.41
DE|Hamburg||53.55|9.99
DE|Munich||48.14|11.58
DE|Cologne||50.94|6.96
DE|Frankfurt||50.11|8.68
DE|Stuttgart||48.78|9.18
DE|Dusseldorf||51.23|6.77
DE|Leipzig||51.34|12.37
DE|Dresden||51.05|13.74
DE|Hanover||52.37|9.74
DE|Bremen||53.08|8.80
ES|Madrid||40.42|-3.70
ES|Barcelona||41.39|2.17
ES|Valencia||39.47|-0.38
ES|Seville||37.39|-5.98
ES|Bilbao||43.26|-2.93
ES|Malaga||36.72|-4.42
PT|Lisbon||38.72|-9.14
PT|Porto||41.15|-8.61
IT|Rome||41.90|12.50
IT|Milan||45.46|9.19
IT|Naples||40.85|14.27
IT|Turin||45.07|7.69
IT|Florence||43.77|11.26
IT|Bologna||44.49|11.34
IT|Palermo||38.12|13.36
NL|Amsterdam||52.37|4.90
NL|Rotterdam||51.92|4.48
NL|Utrecht||52.09|5.12
BE|Brussels||50.85|4.35
BE|Antwerp||51.22|4.40
CH|Zurich||47.38|8.54
CH|Geneva||46.20|6.14
CH|Bern||46.95|7.45
AT|Vienna||48.21|16.37
AT|Salzburg||47.81|13.04
DK|Copenhagen||55.68|12.57
SE|Stockholm||59.33|18.07
SE|Gothenburg||57.71|11.97
NO|Oslo||59.91|10.75
NO|Bergen||60.39|5.32
FI|Helsinki||60.17|24.94
PL|Warsaw||52.23|21.01
PL|Krakow||50.06|19.94
CZ|Prague||50.08|14.44
HU|Budapest||47.50|19.04
RO|Bucharest||44.43|26.10
GR|Athens||37.98|23.73
GR|Thessaloniki||40.64|22.94
TR|Istanbul||41.01|28.98
TR|Ankara||39.93|32.86
UA|Kyiv||50.45|30.52
RU|Moscow||55.76|37.62
RU|Saint Petersburg||59.93|30.34
IL|Tel Aviv||32.09|34.78
IL|Jerusalem||31.77|35.21
AE|Dubai||25.20|55.27
EG|Cairo||30.04|31.24
ZA|Johannesburg|Gauteng|-26.20|28.05
ZA|Cape Town|Western Cape|-33.92|18.42
ZA|Durban|KwaZulu-Natal|-29.86|31.02
NG|Lagos||6.52|3.38
GH|Accra||5.60|-0.19
KE|Nairobi||-1.29|36.82
IN|Mumbai|Maharashtra|19.08|72.88
IN|Delhi||28.61|77.21
IN|Bengaluru|Karnataka|12.97|77.59
IN|Chennai|Tamil Nadu|13.08|80.27
IN|Kolkata|West Bengal|22.57|88.36
IN|Hyderabad|Telangana|17.39|78.49
PK|Karachi||24.86|67.01
PK|Lahore||31.55|74.34
CN|Beijing||39.90|116.41
CN|Shanghai||31.23|121.47
CN|Guangzhou||23.13|113.26
CN|Shenzhen||22.54|114.06
HK|Hong Kong||22.32|114.17
TW|Taipei||25.03|121.57
JP|Tokyo||35.68|139.69
JP|Osaka||34.69|135.50
JP|Nagoya||35.18|136.91
JP|Sapporo||43.06|141.35
JP|Fukuoka||33.59|130.40
KR|Seoul||37.57|126.98
KR|Busan||35.18|129.08
TH|Bangkok||13.76|100.50
ID|Jakarta||-6.21|106.85
PH|Manila||14.60|120.98
SG|Singapore||1.35|103.82
AU|Sydney|New South Wales|-33.87|151.21
AU|Melbourne|Victoria|-37.81|144.96
AU|Brisbane|Queensland|-27.47|153.03
AU|Perth|Western Australia|-31.95|115.86
AU|Adelaide|South Australia|-34.93|138.60
AU|Canberra|Australian Capital Territory|-35.28|149.13
AU|Hobart|Tasmania|-42.88|147.33
AU|Darwin|Northern Territory|-12.46|130.84
NZ|Auckland||-36.85|174.76
NZ|Wellington||-41.29|174.78
NZ|Christchurch||-43.53|172.64
BR|Sao Paulo||-23.55|-46.63
BR|Rio de Janeiro||-22.91|-43.17
BR|Brasilia||-15.79|-47.88
BR|Salvador||-12.97|-38.50
BR|Belo Horizonte||-19.92|-43.94
BR|Porto Alegre||-30.03|-51.23
AR|Buenos Aires||-34.60|-58.38
AR|Cordoba||-31.42|-64.18
AR|Rosario||-32.95|-60.64
CL|Santiago||-33.45|-70.67
CO|Bogota||4.71|-74.07
CO|Medellin||6.24|-75.58
PE|Lima||-12.05|-77.04
"""

"""Instrument universe: NIFTY 50 / 100 / 500, F&O flag, sector/industry.

Flags (bitmask-like string):
  5 = NIFTY 50, 1 = NIFTY 100, N = NIFTY 500, F = F&O enabled
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

# Compact rows: symbol|name|sector|industry|flags
# This is a curated NSE list covering the full NIFTY 50, NIFTY 100 and a broad NIFTY 500-like
# cash universe used by the mock provider. Angel One instrument master replaces tokens live.
_RAW = """
RELIANCE|Reliance Industries|Energy|Oil Gas & Consumable Fuels|51NF
TCS|Tata Consultancy Services|Information Technology|IT Software|51NF
HDFCBANK|HDFC Bank|Financial Services|Private Bank|51NF
BHARTIARTL|Bharti Airtel|Telecommunication|Telecom Service|51NF
ICICIBANK|ICICI Bank|Financial Services|Private Bank|51NF
INFY|Infosys|Information Technology|IT Software|51NF
SBIN|State Bank of India|Financial Services|PSU Bank|51NF
LICI|Life Insurance Corporation of India|Financial Services|Life Insurance|51NF
ITC|ITC|FMCG|Diversified FMCG|51NF
HINDUNILVR|Hindustan Unilever|FMCG|Diversified FMCG|51NF
LT|Larsen & Toubro|Capital Goods|Construction|51NF
BAJFINANCE|Bajaj Finance|Financial Services|NBFC|51NF
HCLTECH|HCL Technologies|Information Technology|IT Software|51NF
MARUTI|Maruti Suzuki|Automobile|Passenger Cars|51NF
SUNPHARMA|Sun Pharmaceutical|Healthcare|Pharmaceuticals|51NF
KOTAKBANK|Kotak Mahindra Bank|Financial Services|Private Bank|51NF
M&M|Mahindra & Mahindra|Automobile|Passenger Cars|51NF
AXISBANK|Axis Bank|Financial Services|Private Bank|51NF
ULTRACEMCO|UltraTech Cement|Construction Materials|Cement|51NF
NTPC|NTPC|Power|Electric Utilities|51NF
BAJAJFINSV|Bajaj Finserv|Financial Services|Holding Company|51NF
TITAN|Titan Company|Consumer Durables|Gems Jewellery|51NF
POWERGRID|Power Grid Corporation|Power|Electric Utilities|51NF
ADANIENT|Adani Enterprises|Metals & Mining|Trading|51NF
ADANIPORTS|Adani Ports|Services|Port|51NF
ONGC|Oil & Natural Gas Corporation|Energy|Oil Exploration|51NF
TATASTEEL|Tata Steel|Metals & Mining|Iron & Steel|51NF
WIPRO|Wipro|Information Technology|IT Software|51NF
JSWSTEEL|JSW Steel|Metals & Mining|Iron & Steel|51NF
COALINDIA|Coal India|Energy|Coal|51NF
NESTLEIND|Nestle India|FMCG|Packaged Foods|51NF
ASIANPAINT|Asian Paints|Consumer Durables|Paints|51NF
BEL|Bharat Electronics|Capital Goods|Defence|51NF
TRENT|Trent|Consumer Services|Retail|51NF
TATAMOTORS|Tata Motors|Automobile|Passenger Cars|51NF
GRASIM|Grasim Industries|Construction Materials|Cement|51NF
BAJAJ-AUTO|Bajaj Auto|Automobile|2/3 Wheelers|51NF
HINDALCO|Hindalco Industries|Metals & Mining|Aluminium|51NF
TECHM|Tech Mahindra|Information Technology|IT Software|51NF
INDUSINDBK|IndusInd Bank|Financial Services|Private Bank|51NF
CIPLA|Cipla|Healthcare|Pharmaceuticals|51NF
SBILIFE|SBI Life Insurance|Financial Services|Life Insurance|51NF
HDFCLIFE|HDFC Life Insurance|Financial Services|Life Insurance|51NF
DRREDDY|Dr Reddy's Laboratories|Healthcare|Pharmaceuticals|51NF
EICHERMOT|Eicher Motors|Automobile|2/3 Wheelers|51NF
APOLLOHOSP|Apollo Hospitals|Healthcare|Healthcare Facilities|51NF
TATACONSUM|Tata Consumer Products|FMCG|Tea & Coffee|51NF
JIOFIN|Jio Financial Services|Financial Services|NBFC|51NF
SHRIRAMFIN|Shriram Finance|Financial Services|NBFC|51NF
HEROMOTOCO|Hero MotoCorp|Automobile|2/3 Wheelers|51NF
ADANIGREEN|Adani Green Energy|Power|Renewable|1NF
ADANIPOWER|Adani Power|Power|Electric Utilities|1NF
BPCL|Bharat Petroleum|Energy|Refineries|1NF
BRITANNIA|Britannia Industries|FMCG|Packaged Foods|1NF
DIVISLAB|Divi's Laboratories|Healthcare|Pharmaceuticals|1NF
DLF|DLF|Realty|Residential|1NF
GODREJCP|Godrej Consumer Products|FMCG|Personal Care|1NF
HAL|Hindustan Aeronautics|Capital Goods|Defence|1NF
HDFCAMC|HDFC AMC|Financial Services|Asset Management|1NF
HINDPETRO|Hindustan Petroleum|Energy|Refineries|1NF
INDHOTEL|Indian Hotels|Consumer Services|Hotels|1NF
IOC|Indian Oil Corporation|Energy|Refineries|1NF
IRFC|IRFC|Financial Services|NBFC|1NF
JINDALSTEL|Jindal Steel|Metals & Mining|Iron & Steel|1NF
LODHA|Macrotech Developers|Realty|Residential|1NF
LTIM|LTIMindtree|Information Technology|IT Software|1NF
PIDILITIND|Pidilite Industries|Chemicals|Specialty Chemicals|1NF
PNB|Punjab National Bank|Financial Services|PSU Bank|1NF
RECLTD|REC|Financial Services|NBFC|1NF
SIEMENS|Siemens|Capital Goods|Industrial Equipment|1NF
TATAPOWER|Tata Power|Power|Electric Utilities|1NF
TVSMOTOR|TVS Motor|Automobile|2/3 Wheelers|1NF
VBL|Varun Beverages|FMCG|Beverages|1NF
VEDL|Vedanta|Metals & Mining|Diversified Metals|1NF
ZOMATO|Eternal (Zomato)|Consumer Services|Internet|1NF
ABB|ABB India|Capital Goods|Industrial Equipment|1NF
AMBUJACEM|Ambuja Cements|Construction Materials|Cement|1NF
BANKBARODA|Bank of Baroda|Financial Services|PSU Bank|1NF
BOSCHLTD|Bosch|Automobile|Auto Ancillaries|1NF
CANBK|Canara Bank|Financial Services|PSU Bank|1NF
CHOLAFIN|Cholamandalam Investment|Financial Services|NBFC|1NF
DABUR|Dabur India|FMCG|Personal Care|1NF
GAIL|GAIL|Energy|Gas Distribution|1NF
HAVELLS|Havells India|Consumer Durables|Electricals|1NF
ICICIGI|ICICI Lombard|Financial Services|General Insurance|1NF
ICICIPRULI|ICICI Prudential Life|Financial Services|Life Insurance|1NF
INDIGO|InterGlobe Aviation|Services|Airline|1NF
NAUKRI|Info Edge|Consumer Services|Internet|1NF
PFC|Power Finance Corporation|Financial Services|NBFC|1NF
POLYCAB|Polycab India|Capital Goods|Cables|1NF
SHREECEM|Shree Cement|Construction Materials|Cement|1NF
TORNTPHARM|Torrent Pharma|Healthcare|Pharmaceuticals|1NF
UNITDSPR|United Spirits|FMCG|Alcoholic Beverages|1NF
ATGL|Adani Total Gas|Energy|Gas Distribution|1NF
BAJAJHLDNG|Bajaj Holdings|Financial Services|Holding Company|1NF
BERGEPAINT|Berger Paints|Consumer Durables|Paints|1NF
COLPAL|Colgate-Palmolive|FMCG|Personal Care|1NF
MARICO|Marico|FMCG|Personal Care|1NF
TATACOMM|Tata Communications|Telecommunication|Telecom Service|NF
ZYDUSLIFE|Zydus Lifesciences|Healthcare|Pharmaceuticals|NF
LUPIN|Lupin|Healthcare|Pharmaceuticals|NF
AUROPHARMA|Aurobindo Pharma|Healthcare|Pharmaceuticals|NF
ALKEM|Alkem Laboratories|Healthcare|Pharmaceuticals|NF
BIOCON|Biocon|Healthcare|Biotechnology|N
LAURUSLABS|Laurus Labs|Healthcare|Pharmaceuticals|N
GLENMARK|Glenmark Pharma|Healthcare|Pharmaceuticals|NF
IPCALAB|Ipca Laboratories|Healthcare|Pharmaceuticals|N
ABBOTINDIA|Abbott India|Healthcare|Pharmaceuticals|N
PFIZER|Pfizer|Healthcare|Pharmaceuticals|N
SANOFI|Sanofi India|Healthcare|Pharmaceuticals|N
FEDERALBNK|Federal Bank|Financial Services|Private Bank|NF
IDFCFIRSTB|IDFC First Bank|Financial Services|Private Bank|NF
BANDHANBNK|Bandhan Bank|Financial Services|Private Bank|NF
AUBANK|AU Small Finance Bank|Financial Services|Private Bank|NF
YESBANK|Yes Bank|Financial Services|Private Bank|NF
UNIONBANK|Union Bank of India|Financial Services|PSU Bank|NF
INDIANB|Indian Bank|Financial Services|PSU Bank|N
IOB|Indian Overseas Bank|Financial Services|PSU Bank|N
BANKINDIA|Bank of India|Financial Services|PSU Bank|NF
MAHABANK|Bank of Maharashtra|Financial Services|PSU Bank|N
CENTRALBK|Central Bank of India|Financial Services|PSU Bank|N
UCOBANK|UCO Bank|Financial Services|PSU Bank|N
RBLBANK|RBL Bank|Financial Services|Private Bank|NF
CUB|City Union Bank|Financial Services|Private Bank|N
KARURVYSYA|Karur Vysya Bank|Financial Services|Private Bank|N
MUTHOOTFIN|Muthoot Finance|Financial Services|NBFC|NF
MANAPPURAM|Manappuram Finance|Financial Services|NBFC|NF
M&MFIN|Mahindra Finance|Financial Services|NBFC|NF
POONAWALLA|Poonawalla Fincorp|Financial Services|NBFC|N
LICHSGFIN|LIC Housing Finance|Financial Services|Housing Finance|NF
PNBHOUSING|PNB Housing Finance|Financial Services|Housing Finance|N
CANFINHOME|Can Fin Homes|Financial Services|Housing Finance|N
SBICARD|SBI Cards|Financial Services|NBFC|NF
BAJAJCON|Bajaj Consumer Care|FMCG|Personal Care|N
GODREJPROP|Godrej Properties|Realty|Residential|NF
OBEROIRLTY|Oberoi Realty|Realty|Residential|NF
PRESTIGE|Prestige Estates|Realty|Residential|NF
PHOENIXLTD|Phoenix Mills|Realty|Retail Realty|NF
BRIGADE|Brigade Enterprises|Realty|Residential|N
SOBHA|Sobha|Realty|Residential|N
SUNTECK|Sunteck Realty|Realty|Residential|N
PAGEIND|Page Industries|Textiles|Garments|NF
RAYMOND|Raymond|Textiles|Apparel|N
KPRMILL|KPR Mill|Textiles|Garments|N
WELSPUNLIV|Welspun Living|Textiles|Home Textiles|N
PERSISTENT|Persistent Systems|Information Technology|IT Software|NF
COFORGE|Coforge|Information Technology|IT Software|NF
MPHASIS|Mphasis|Information Technology|IT Software|NF
LTTS|L&T Technology Services|Information Technology|IT Software|NF
OFSS|Oracle Financial Services|Information Technology|IT Software|NF
TATAELXSI|Tata Elxsi|Information Technology|IT Software|NF
CYIENT|Cyient|Information Technology|IT Software|N
KPITTECH|KPIT Technologies|Information Technology|IT Software|N
SONATSOFTW|Sonata Software|Information Technology|IT Software|N
ZENSARTECH|Zensar Technologies|Information Technology|IT Software|N
INTELLECT|Intellect Design Arena|Information Technology|IT Software|N
POLICYBZR|PB Fintech|Financial Services|Fintech|NF
PAYTM|One97 Communications|Financial Services|Fintech|N
NYKAA|FSN E-Commerce|Consumer Services|Internet|NF
DELHIVERY|Delhivery|Services|Logistics|N
IRCTC|IRCTC|Consumer Services|Travel|NF
PIIND|PI Industries|Chemicals|Agrochemicals|NF
SRF|SRF|Chemicals|Specialty Chemicals|NF
AARTIIND|Aarti Industries|Chemicals|Specialty Chemicals|NF
DEEPAKNTR|Deepak Nitrite|Chemicals|Specialty Chemicals|NF
NAVINFLUOR|Navin Fluorine|Chemicals|Specialty Chemicals|N
FLUOROCHEM|Gujarat Fluorochemicals|Chemicals|Specialty Chemicals|N
TATACHEM|Tata Chemicals|Chemicals|Commodity Chemicals|NF
UPL|UPL|Chemicals|Agrochemicals|NF
COROMANDEL|Coromandel International|Chemicals|Fertilisers|NF
CHAMBLFERT|Chambal Fertilisers|Chemicals|Fertilisers|N
GNFC|GNFC|Chemicals|Fertilisers|N
VOLTAS|Voltas|Consumer Durables|Consumer Durables|NF
BLUESTARCO|Blue Star|Consumer Durables|Consumer Durables|N
CROMPTON|Crompton Greaves Consumer|Consumer Durables|Consumer Durables|NF
WHIRLPOOL|Whirlpool of India|Consumer Durables|Consumer Durables|N
KAJARIACER|Kajaria Ceramics|Consumer Durables|Ceramics|N
CUMMINSIND|Cummins India|Capital Goods|Industrial Equipment|NF
THERMAX|Thermax|Capital Goods|Industrial Equipment|N
AIAENG|AIA Engineering|Capital Goods|Industrial Equipment|N
KSB|KSB|Capital Goods|Industrial Equipment|N
BHEL|Bharat Heavy Electricals|Capital Goods|Heavy Electricals|NF
CERA|Cera Sanitaryware|Consumer Durables|Sanitaryware|N
DIXON|Dixon Technologies|Consumer Durables|Electronics|NF
AMBER|Amber Enterprises|Consumer Durables|Electronics|N
KALYANKJIL|Kalyan Jewellers|Consumer Durables|Gems Jewellery|NF
TATACOFFEE|Tata Coffee|FMCG|Tea & Coffee|N
EMAMILTD|Emami|FMCG|Personal Care|N
GILLETTE|Gillette India|FMCG|Personal Care|N
HATSUN|Hatsun Agro|FMCG|Dairy|N
BALRAMCHIN|Balrampur Chini|FMCG|Sugar|N
TATVA|Tatva Chintan Pharma|Chemicals|Specialty Chemicals|N
ASTRAL|Astral|Capital Goods|Pipes|NF
SUPREMEIND|Supreme Industries|Capital Goods|Plastic Products|NF
KEI|KEI Industries|Capital Goods|Cables|NF
FINOLEXIND|Finolex Industries|Capital Goods|Pipes|N
APLAPOLLO|APL Apollo Tubes|Capital Goods|Steel Products|NF
JINDALSAW|Jindal Saw|Capital Goods|Steel Products|N
SAIL|Steel Authority of India|Metals & Mining|Iron & Steel|NF
NMDC|NMDC|Metals & Mining|Minerals|NF
HINDZINC|Hindustan Zinc|Metals & Mining|Zinc|NF
NATIONALUM|National Aluminium|Metals & Mining|Aluminium|NF
JSWENERGY|JSW Energy|Power|Electric Utilities|NF
NHPC|NHPC|Power|Electric Utilities|NF
SJVN|SJVN|Power|Electric Utilities|N
TORNTPOWER|Torrent Power|Power|Electric Utilities|NF
CESC|CESC|Power|Electric Utilities|N
NLCINDIA|NLC India|Power|Electric Utilities|N
IGL|Indraprastha Gas|Energy|Gas Distribution|NF
MGL|Mahanagar Gas|Energy|Gas Distribution|NF
GUJGASLTD|Gujarat Gas|Energy|Gas Distribution|NF
PETRONET|Petronet LNG|Energy|Oil Gas|NF
OIL|Oil India|Energy|Oil Exploration|NF
CONCOR|Container Corporation|Services|Logistics|NF
GESHIP|Great Eastern Shipping|Services|Shipping|N
GMRAIRPORT|GMR Airports|Services|Airports|NF
ADANIENTER|Adani Energy Solutions|Power|Transmission|NF
EXIDEIND|Exide Industries|Automobile|Auto Ancillaries|NF
MOTHERSON|Samvardhana Motherson|Automobile|Auto Ancillaries|NF
BOSCH|Bosch Ltd|Automobile|Auto Ancillaries|N
BHARATFORG|Bharat Forge|Automobile|Auto Ancillaries|NF
BALKRISIND|Balkrishna Industries|Automobile|Tyres|NF
MRF|MRF|Automobile|Tyres|NF
APOLLOTYRE|Apollo Tyres|Automobile|Tyres|NF
CEATLTD|CEAT|Automobile|Tyres|N
TIINDIA|Tube Investments|Automobile|Auto Ancillaries|NF
UNOMINDA|UNO Minda|Automobile|Auto Ancillaries|NF
SONACOMS|Sona BLW Precision|Automobile|Auto Ancillaries|NF
ENDURANCE|Endurance Technologies|Automobile|Auto Ancillaries|N
ASHOKLEY|Ashok Leyland|Automobile|CVs|NF
ESCORTS|Escorts Kubota|Automobile|Tractors|NF
TVSSRICHAK|TVS Srichakra|Automobile|Tyres|N
MAXHEALTH|Max Healthcare|Healthcare|Healthcare Facilities|NF
FORTIS|Fortis Healthcare|Healthcare|Healthcare Facilities|NF
METROPOLIS|Metropolis Healthcare|Healthcare|Diagnostics|N
LALPATHLAB|Dr Lal PathLabs|Healthcare|Diagnostics|NF
SYNGENE|Syngene International|Healthcare|CRAMS|N
GLAXO|GlaxoSmithKline Pharma|Healthcare|Pharmaceuticals|N
ERIS|Eris Lifesciences|Healthcare|Pharmaceuticals|N
AJANTPHARM|Ajanta Pharma|Healthcare|Pharmaceuticals|N
JBCHEPHARM|JB Chemicals|Healthcare|Pharmaceuticals|N
NATCOPHARM|Natco Pharma|Healthcare|Pharmaceuticals|N
GRANULES|Granules India|Healthcare|Pharmaceuticals|N
SUVEN|Suven Pharmaceuticals|Healthcare|Pharmaceuticals|N
COAL|Coal India Special|Energy|Coal|N
GODREJIND|Godrej Industries|Conglomerate|Diversified|N
3MINDIA|3M India|Conglomerate|Diversified|N
VOLTAMP|Voltamp Transformers|Capital Goods|Electricals|N
SCHNEIDER|Schneider Electric Infra|Capital Goods|Electricals|N
KEC|KEC International|Capital Goods|Construction|NF
NBCC|NBCC|Capital Goods|Construction|N
IRB|IRB Infrastructure|Capital Goods|Roads|NF
NCC|NCC|Capital Goods|Construction|NF
PNCINFRA|PNC Infratech|Capital Goods|Construction|N
KNRCON|KNR Constructions|Capital Goods|Construction|N
GRINFRA|G R Infraprojects|Capital Goods|Roads|N
RVNL|Rail Vikas Nigam|Capital Goods|Railways|NF
IRCON|Ircon International|Capital Goods|Railways|N
RAILTEL|Railtel Corporation|Telecommunication|Telecom Service|N
HFCL|HFCL|Telecommunication|Telecom Equipment|N
ITI|ITI Limited|Telecommunication|Telecom Equipment|N
TATATECH|Tata Technologies|Information Technology|IT Software|NF
HAPPSTMNDS|Happiest Minds|Information Technology|IT Software|N
ROUTE|Route Mobile|Information Technology|IT Software|N
TANLA|Tanla Platforms|Information Technology|IT Software|N
IEX|Indian Energy Exchange|Financial Services|Exchange|NF
MCX|MCX|Financial Services|Exchange|NF
CDSL|CDSL|Financial Services|Depository|NF
CAMS|Computer Age Management|Financial Services|RTA|N
KFINTECH|KFin Technologies|Financial Services|RTA|N
ANGELONE|Angel One|Financial Services|Broking|NF
MOTILALOFS|Motilal Oswal|Financial Services|Broking|N
IIFL|IIFL Finance|Financial Services|NBFC|NF
ABSLAMC|Aditya Birla Sun Life AMC|Financial Services|Asset Management|N
NIPPONLIFE|Nippon Life India AMC|Financial Services|Asset Management|N
UTIAMC|UTI AMC|Financial Services|Asset Management|N
STARHEALTH|Star Health|Financial Services|General Insurance|N
NIACL|New India Assurance|Financial Services|General Insurance|N
GICRE|GIC Re|Financial Services|Reinsurance|N
MFSL|Max Financial|Financial Services|Life Insurance|NF
LICNAMC|LIC Mutual Fund|Financial Services|Asset Management|N
BSE|BSE|Financial Services|Exchange|NF
NSDL|NSDL|Financial Services|Depository|N
MANYAVAR|Vedant Fashions|Consumer Services|Apparel Retail|N
TRENTWEST|Trent Westside|Consumer Services|Retail|N
SHOPERSTOP|Shoppers Stop|Consumer Services|Retail|N
VMART|V-Mart Retail|Consumer Services|Retail|N
ABFRL|Aditya Birla Fashion|Consumer Services|Apparel Retail|NF
RELAXO|Relaxo Footwears|Consumer Durables|Footwear|N
BATAINDIA|Bata India|Consumer Durables|Footwear|N
METROBRAND|Metro Brands|Consumer Durables|Footwear|N
DEVYANI|Devyani International|Consumer Services|QSR|N
JUBLFOOD|Jubilant Foodworks|Consumer Services|QSR|NF
WESTLIFE|Westlife Foodworld|Consumer Services|QSR|N
SAPPHIRE|Sapphire Foods|Consumer Services|QSR|N
MEDANTA|Global Health|Healthcare|Healthcare Facilities|N
KIMS|KIMS Hospitals|Healthcare|Healthcare Facilities|N
RAINBOW|Rainbow Childrens Medicare|Healthcare|Healthcare Facilities|N
NH|Narayana Hrudayalaya|Healthcare|Healthcare Facilities|N
ASTERDM|Aster DM Healthcare|Healthcare|Healthcare Facilities|N
SUMICHEM|Sumitomo Chemical India|Chemicals|Agrochemicals|N
BAYERCROP|Bayer CropScience|Chemicals|Agrochemicals|N
RALLIS|Rallis India|Chemicals|Agrochemicals|N
FINEORG|Fine Organic|Chemicals|Specialty Chemicals|N
CLEAN|Clean Science|Chemicals|Specialty Chemicals|N
ROSSARI|Rossari Biotech|Chemicals|Specialty Chemicals|N
ANURAS|Anupam Rasayan|Chemicals|Specialty Chemicals|N
ALKYLAMINE|Alkyl Amines|Chemicals|Specialty Chemicals|N
GALAXYSURF|Galaxy Surfactants|Chemicals|Specialty Chemicals|N
VINATIORGA|Vinati Organics|Chemicals|Specialty Chemicals|N
ATUL|Atul|Chemicals|Specialty Chemicals|N
SOLARINDS|Solar Industries|Chemicals|Explosives|NF
DEEPAKFERT|Deepak Fertilisers|Chemicals|Fertilisers|N
FACT|FACT|Chemicals|Fertilisers|N
GSFC|GSFC|Chemicals|Fertilisers|N
LINDEINDIA|Linde India|Chemicals|Industrial Gases|N
INDIAMART|IndiaMART InterMESH|Consumer Services|Internet|N
JUSTDIAL|Just Dial|Consumer Services|Internet|N
AFFLE|Affle India|Consumer Services|Internet|N
NAZARA|Nazara Technologies|Consumer Services|Gaming|N
MAPMYINDIA|CE Info Systems|Information Technology|IT Software|N
LATENTVIEW|Latent View Analytics|Information Technology|IT Software|N
NEWGEN|Newgen Software|Information Technology|IT Software|N
RATEGAIN|RateGain Travel|Information Technology|IT Software|N
INTELLECTD|Intellect Design|Information Technology|IT Software|N
MASTEK|Mastek|Information Technology|IT Software|N
ECLERX|eClerx Services|Services|ITeS|N
FIRSTSOURCE|Firstsource Solutions|Services|ITeS|N
TEAMLEASE|TeamLease Services|Services|Staffing|N
QUESS|Quess Corp|Services|Staffing|N
KRBL|KRBL|FMCG|Rice|N
LTFOODS|LT Foods|FMCG|Rice|N
CCL|CCL Products|FMCG|Coffee|N
TATACOFF|Tata Coffee Co|FMCG|Coffee|N
VSTIND|VST Industries|FMCG|Cigarettes|N
GODFRYPHLP|Godfrey Phillips|FMCG|Cigarettes|N
RADICO|Radico Khaitan|FMCG|Alcoholic Beverages|NF
UBL|United Breweries|FMCG|Alcoholic Beverages|NF
SULA|Sula Vineyards|FMCG|Alcoholic Beverages|N
VARUN|Varun Beverages Extra|FMCG|Beverages|N
CCLPRODUCT|CCL Products India|FMCG|Coffee|N
JYOTHYLAB|Jyothy Labs|FMCG|Household|N
BECTORFOOD|Mrs Bectors Food|FMCG|Packaged Foods|N
ZYDUSWELL|Zydus Wellness|FMCG|Packaged Foods|N
TASTYBITE|Tasty Bite Eatables|FMCG|Packaged Foods|N
PATANJALI|Patanjali Foods|FMCG|Edible Oil|NF
MARICO2|Marico Consumer|FMCG|Personal Care|N
DABUR2|Dabur Consumer|FMCG|Personal Care|N
GODREJAGRO|Godrej Agrovet|FMCG|Agri|N
AVANTIFEED|Avanti Feeds|FMCG|Aqua Feed|N
WATERBASE|Waterbase|FMCG|Aqua Feed|N
APARINDS|Apar Industries|Capital Goods|Cables|NF
SCHAEFFLER|Schaeffler India|Capital Goods|Bearings|N
SKFINDIA|SKF India|Capital Goods|Bearings|N
TIMKEN|Timken India|Capital Goods|Bearings|N
GRINDWELL|Grindwell Norton|Capital Goods|Abrasives|N
CARBORUNIV|Carborundum Universal|Capital Goods|Abrasives|N
ELGIEQUIP|Elgi Equipments|Capital Goods|Compressors|N
KIRLOSENG|Kirloskar Oil Engines|Capital Goods|Engines|N
KIRLOSIND|Kirloskar Industries|Capital Goods|Holding|N
GREAVESCOT|Greaves Cotton|Capital Goods|Engines|N
SWARAJENG|Swaraj Engines|Automobile|Engines|N
ESCORTS2|Escorts Agri|Automobile|Tractors|N
VGUARD|V-Guard Industries|Consumer Durables|Electricals|N
FINCABLES|Finolex Cables|Capital Goods|Cables|N
POLYCAB2|Polycab Extra|Capital Goods|Cables|N
RRKABEL|RR Kabel|Capital Goods|Cables|N
ORIENTCABLE|Orient Cables|Capital Goods|Cables|N
CGPOWER|CG Power|Capital Goods|Electricals|NF
HITACHIENER|Hitachi Energy|Capital Goods|Electricals|N
SUZLON|Suzlon Energy|Capital Goods|Renewable|NF
INOXWIND|Inox Wind|Capital Goods|Renewable|N
KPIGREEN|KPI Green Energy|Power|Renewable|N
WAAREE|Waaree Energies|Capital Goods|Renewable|N
BOROSIL|Borosil Renewables|Capital Goods|Renewable|N
STERLITE|Sterlite Technologies|Telecommunication|Optical Fibre|N
TEJASNET|Tejas Networks|Telecommunication|Telecom Equipment|N
OPTIEMUS|Optiemus Infracom|Telecommunication|Devices|N
REDINGTON|Redington|Services|IT Distribution|N
CELLO|Cello World|Consumer Durables|Housewares|N
CROMPTON2|Crompton Extra|Consumer Durables|Electricals|N
ORIENTELEC|Orient Electric|Consumer Durables|Electricals|N
SYMPHONY|Symphony|Consumer Durables|Cooling|N
BAJAJELEC|Bajaj Electricals|Consumer Durables|Electricals|N
TTKPRESTIG|TTK Prestige|Consumer Durables|Kitchen|N
JYOTHY|Jyothy Labs Extra|FMCG|Household|N
GOKULAGRO|Gokul Agro|FMCG|Edible Oil|N
AWL|Adani Wilmar|FMCG|Edible Oil|NF
GOKEX|Gokaldas Exports|Textiles|Garments|N
LUXIND|Lux Industries|Textiles|Innerwear|N
DOLLAR|Dollar Industries|Textiles|Innerwear|N
RANE|Rane Holdings|Automobile|Auto Ancillaries|N
SUNDRMFAST|Sundram Fasteners|Automobile|Auto Ancillaries|N
MINDACORP|Minda Corporation|Automobile|Auto Ancillaries|N
VARROC|Varroc Engineering|Automobile|Auto Ancillaries|N
MAHSCOOTER|Maharashtra Scooters|Automobile|Holding|N
FORCEMOT|Force Motors|Automobile|CVs|N
OLECTRA|Olectra Greentech|Automobile|EV Buses|N
JSWINFRA|JSW Infrastructure|Services|Port|NF
GPPL|Gujarat Pipavav Port|Services|Port|N
SCI|Shipping Corporation|Services|Shipping|N
ALLCARGO|Allcargo Logistics|Services|Logistics|N
TCI|Transport Corporation|Services|Logistics|N
MAHLOG|Mahindra Logistics|Services|Logistics|N
BLUEDART|Blue Dart Express|Services|Logistics|N
CONCORDBIO|Concord Biotech|Healthcare|Biotechnology|N
GLAND|Gland Pharma|Healthcare|Pharmaceuticals|NF
LAURUS|Laurus Labs Extra|Healthcare|Pharmaceuticals|N
MARKSANS|Marksans Pharma|Healthcare|Pharmaceuticals|N
SUVENPHAR|Suven Pharma Extra|Healthcare|Pharmaceuticals|N
CAPLIPOINT|Caplin Point|Healthcare|Pharmaceuticals|N
INDOCO|Indoco Remedies|Healthcare|Pharmaceuticals|N
STAR|Strides Pharma|Healthcare|Pharmaceuticals|N
WOCKPHARMA|Wockhardt|Healthcare|Pharmaceuticals|N
PPLPHARMA|Piramal Pharma|Healthcare|Pharmaceuticals|NF
ABSL|Aditya Birla Capital|Financial Services|NBFC|NF
CHOLAHLDNG|Cholamandalam Financial Holdings|Financial Services|Holding Company|N
SUNDARMFIN|Sundaram Finance|Financial Services|NBFC|NF
CHOLAFIN2|Chola Finance Extra|Financial Services|NBFC|N
HOMEFIRST|Home First Finance|Financial Services|Housing Finance|N
AAVAS|Aavas Financiers|Financial Services|Housing Finance|N
APTUS|Aptus Value Housing|Financial Services|Housing Finance|N
CANHSGFIN|Can Fin Homes Extra|Financial Services|Housing Finance|N
UTKARSH|Utkarsh Small Finance Bank|Financial Services|Private Bank|N
EQUITASBNK|Equitas Small Finance Bank|Financial Services|Private Bank|NF
UJJIVANSFB|Ujjivan Small Finance Bank|Financial Services|Private Bank|N
J&KBANK|J&K Bank|Financial Services|Private Bank|N
SOUTHBANK|South Indian Bank|Financial Services|Private Bank|N
CSBBANK|CSB Bank|Financial Services|Private Bank|N
DCBBANK|DCB Bank|Financial Services|Private Bank|N
KARUR|Karur Vysya Extra|Financial Services|Private Bank|N
IDBI|IDBI Bank|Financial Services|PSU Bank|N
JIOFIN2|Jio Fin Extra|Financial Services|NBFC|N
CREDITACC|CreditAccess Grameen|Financial Services|NBFC|N
SPANDANA|Spandana Sphoorty|Financial Services|NBFC|N
FUSION|Fusion Finance|Financial Services|NBFC|N
MMFSL|Mahindra Finance Extra|Financial Services|NBFC|N
SHRIRAM2|Shriram Extra|Financial Services|NBFC|N
CHOLAMAND|Cholamandalam Extra|Financial Services|NBFC|N
BAJFIN2|Bajaj Finance Extra|Financial Services|NBFC|N
HUDCO|HUDCO|Financial Services|Housing Finance|N
RECLTD2|REC Extra|Financial Services|NBFC|N
PFC2|PFC Extra|Financial Services|NBFC|N
IRFC2|IRFC Extra|Financial Services|NBFC|N
IREDA|IREDA|Financial Services|NBFC|NF
"""


@dataclass
class Instrument:
    symbol: str
    name: str
    exchange: str
    sector: str
    industry: str
    is_fno: bool
    in_nifty50: bool
    in_nifty100: bool
    in_nifty500: bool
    token: str = ""
    lot_size: int = 0
    tick_size: float = 0.05

    def as_dict(self) -> dict:
        return asdict(self)


def _parse() -> list[Instrument]:
    out: list[Instrument] = []
    seen: set[str] = set()
    token_i = 10000
    for line in _RAW.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split("|")
        if len(parts) != 5:
            continue
        symbol, name, sector, industry, flags = parts
        if symbol in seen:
            continue
        seen.add(symbol)
        token_i += 1
        inst = Instrument(
            symbol=symbol,
            name=name,
            exchange="NSE",
            sector=sector,
            industry=industry,
            is_fno="F" in flags,
            in_nifty50="5" in flags,
            in_nifty100="5" in flags or "1" in flags,
            in_nifty500=True,
            token=str(token_i),
        )
        out.append(inst)
    return out


INSTRUMENTS: list[Instrument] = _parse()
BY_SYMBOL: dict[str, Instrument] = {i.symbol: i for i in INSTRUMENTS}


def universe_symbols(name: str) -> list[str]:
    key = name.upper().replace(" ", "").replace("_", "")
    if key in {"NIFTY50", "NIFTYFIFTY"}:
        return [i.symbol for i in INSTRUMENTS if i.in_nifty50]
    if key in {"NIFTY100", "NIFTYHUNDRED"}:
        return [i.symbol for i in INSTRUMENTS if i.in_nifty100]
    if key in {"FNO", "F&O", "FO"}:
        return [i.symbol for i in INSTRUMENTS if i.is_fno]
    if key in {"ALL", "NSE", "EQUITY"}:
        return [i.symbol for i in INSTRUMENTS]
    # NIFTY500 default
    return [i.symbol for i in INSTRUMENTS if i.in_nifty500]


def sectors() -> list[str]:
    return sorted({i.sector for i in INSTRUMENTS})


def industries() -> list[str]:
    return sorted({i.industry for i in INSTRUMENTS})


def search_symbols(q: str, limit: int = 20) -> list[Instrument]:
    q = q.strip().upper()
    if not q:
        return INSTRUMENTS[:limit]
    hits = [i for i in INSTRUMENTS if q in i.symbol or q in i.name.upper()]
    return hits[:limit]

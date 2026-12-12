"""Official Uzbekistan administrative-area name catalog.

District and city names are transcribed from the National Statistics Committee
SIAT district classifier (dataset 2.01.01.0036). Coordinates are intentionally
not embedded here; they must be resolved and parent-region validated separately.
"""

REGIONS = [
    {"id":"kr","name":"Qoraqalpog‘iston Respublikasi","districts":["Amudaryo tumani","Beruniy tumani","Bo‘zatov tumani","Qorao‘zak tumani","Kegeyli tumani","Qo‘ng‘irot tumani","Qanliko‘l tumani","Mo‘ynoq tumani","Nukus tumani","Taxiatosh tumani","Taxtako‘pir tumani","To‘rtko‘l tumani","Xo‘jayli tumani","Chimboy tumani","Shumanay tumani","Ellikqal’a tumani"],"cities":["Nukus shahri"]},
    {"id":"an","name":"Andijon viloyati","districts":["Oltinko‘l tumani","Andijon tumani","Baliqchi tumani","Bo‘ston tumani","Buloqboshi tumani","Jalaquduq tumani","Izboskan tumani","Ulug‘nor tumani","Qo‘rg‘ontepa tumani","Asaka tumani","Marhamat tumani","Shahrixon tumani","Paxtaobod tumani","Xo‘jaobod tumani"],"cities":["Andijon shahri","Xonobod shahri"]},
    {"id":"bu","name":"Buxoro viloyati","districts":["Olot tumani","Buxoro tumani","Vobkent tumani","G‘ijduvon tumani","Kogon tumani","Qorako‘l tumani","Qorovulbozor tumani","Peshku tumani","Romitan tumani","Jondor tumani","Shofirkon tumani"],"cities":["Buxoro shahri","Kogon shahri"]},
    {"id":"ji","name":"Jizzax viloyati","districts":["Arnasoy tumani","Baxmal tumani","G‘allaorol tumani","Sharof Rashidov tumani","Do‘stlik tumani","Zomin tumani","Zarbdor tumani","Mirzacho‘l tumani","Zafarobod tumani","Paxtakor tumani","Forish tumani","Yangiobod tumani"],"cities":["Jizzax shahri"]},
    {"id":"qa","name":"Qashqadaryo viloyati","districts":["G‘uzor tumani","Dehqonobod tumani","Qamashi tumani","Qarshi tumani","Koson tumani","Kitob tumani","Mirishkor tumani","Muborak tumani","Nishon tumani","Kasbi tumani","Chiroqchi tumani","Shahrisabz tumani","Yakkabog‘ tumani","Ko‘kdala tumani"],"cities":["Qarshi shahri","Shahrisabz shahri"]},
    {"id":"na","name":"Navoiy viloyati","districts":["Konimex tumani","Qiziltepa tumani","Navbahor tumani","Karmana tumani","Nurota tumani","Tomdi tumani","Uchquduq tumani","Xatirchi tumani"],"cities":["Navoiy shahri","Zarafshon shahri","G‘ozg‘on shahri"]},
    {"id":"nm","name":"Namangan viloyati","districts":["Mingbuloq tumani","Kosonsoy tumani","Namangan tumani","Norin tumani","Pop tumani","To‘raqo‘rg‘on tumani","Uychi tumani","Uchqo‘rg‘on tumani","Chortoq tumani","Chust tumani","Yangiqo‘rg‘on tumani"],"cities":["Namangan shahri"],"city_districts":{"Namangan shahri":["Davlatobod tumani","Yangi Namangan tumani"]}},
    {"id":"sa","name":"Samarqand viloyati","districts":["Oqdaryo tumani","Bulung‘ur tumani","Jomboy tumani","Ishtixon tumani","Kattaqo‘rg‘on tumani","Qo‘shrabot tumani","Narpay tumani","Payariq tumani","Pastdarg‘om tumani","Paxtachi tumani","Samarqand tumani","Nurobod tumani","Urgut tumani","Tayloq tumani"],"cities":["Samarqand shahri","Kattaqo‘rg‘on shahri"]},
    {"id":"su","name":"Surxondaryo viloyati","districts":["Oltinsoy tumani","Angor tumani","Bandixon tumani","Boysun tumani","Muzrabot tumani","Denov tumani","Jarqo‘rg‘on tumani","Qumqo‘rg‘on tumani","Qiziriq tumani","Sariosiyo tumani","Termiz tumani","Uzun tumani","Sherobod tumani","Sho‘rchi tumani"],"cities":["Termiz shahri"]},
    {"id":"si","name":"Sirdaryo viloyati","districts":["Oqoltin tumani","Boyovut tumani","Sayxunobod tumani","Guliston tumani","Sardoba tumani","Mirzaobod tumani","Sirdaryo tumani","Xovos tumani"],"cities":["Guliston shahri","Shirin shahri","Yangiyer shahri"]},
    {"id":"to","name":"Toshkent viloyati","districts":["Oqqo‘rg‘on tumani","Ohangaron tumani","Bekobod tumani","Bo‘stonliq tumani","Bo‘ka tumani","Quyi Chirchiq tumani","Zangiota tumani","Yuqori Chirchiq tumani","Qibray tumani","Parkent tumani","Piskent tumani","O‘rtachirchiq tumani","Chinoz tumani","Yangiyo‘l tumani","Toshkent tumani"],"cities":["Nurafshon shahri","Olmaliq shahri","Angren shahri","Bekobod shahri","Chirchiq shahri","Ohangaron shahri","Yangiyo‘l shahri"]},
    {"id":"fa","name":"Farg‘ona viloyati","districts":["Oltiariq tumani","Qo‘shtepa tumani","Bog‘dod tumani","Buvayda tumani","Beshariq tumani","Quva tumani","Uchko‘prik tumani","Rishton tumani","So‘x tumani","Toshloq tumani","O‘zbekiston tumani","Farg‘ona tumani","Dang‘ara tumani","Furqat tumani","Yozyovon tumani"],"cities":["Farg‘ona shahri","Qo‘qon shahri","Quvasoy shahri","Marg‘ilon shahri"]},
    {"id":"xo","name":"Xorazm viloyati","districts":["Bog‘ot tumani","Gurlan tumani","Qo‘shko‘pir tumani","Urganch tumani","Xazorasp tumani","Tuproqqal’a tumani","Xonqa tumani","Xiva tumani","Shovot tumani","Yangiariq tumani","Yangibozor tumani"],"cities":["Urganch shahri","Xiva shahri"]},
    {"id":"ts","name":"Toshkent shahri","districts":["Uchtepa tumani","Bektemir tumani","Yunusobod tumani","Mirzo Ulug‘bek tumani","Mirobod tumani","Shayxontohur tumani","Olmazor tumani","Sirg‘ali tumani","Yakkasaroy tumani","Yashnobod tumani","Yangihayot tumani","Chilonzor tumani"],"cities":[]},
]

def area_menu_options(region):
    """Return selectable city/district entries and nested city-district menus.

    Each city remains directly selectable, even when it also contains
    separately selectable internal districts.
    """
    options = []
    cities = region["cities"]
    districts = region["districts"]
    nested = region.get("city_districts", {})

    for index, name in enumerate(cities):
        options.append(("area", index, name))
        if name in nested and nested[name]:
            options.append(
                ("citydistricts", index, f"{name} — ichki tumanlari")
            )

    offset = len(cities)
    for index, name in enumerate(districts, start=offset):
        options.append(("area", index, name))

    return options
\n
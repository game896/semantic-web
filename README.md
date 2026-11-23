# Dnevnik

- Upoznao sam se sa tim šta je CRIS: sistem za evidenciju naučnog rada u kome su veze (ko je napisao koji rad, u kom je časopisu, koga citira) tačno zapisane u bazi.
- Napravio sam mali CRIS za istu oblast: iz OpenAlex-a sam učitao radove osam seed autora u SQLite bazu sa tabelama za radove, autore, časopise, ključne reči i citate.
- Dodao sam jednostavan web interfejs sa gotovim pitanjima (koautori, najveći časopisi, najcitiraniji radovi) i stranicama za autore, radove i časopise.
- Upoznao sam se sa pretragom po značenju: upit se pretvara u vektor i poredi sa vektorima zapisa u bazi.
- Upoznao sam se sa kosinusnom sličnošću kao merom po kojoj se rezultati rangiraju.
- Upoznao sam se sa vektorskom bazom (Chroma) i pretragom najbližih vektora, posebno za radove, autore, časopise i pojmove.
- Upoznao sam se sa FastAPI i Jinja za pravljenje jednostavne web stranice za pretragu.
- Istražio sam kako embedding može da predstavi radove, autore, pojmove i časopise u jednom prostoru, gde se povezanost računa kao sličnost.

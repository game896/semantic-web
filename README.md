# Dnevnik

- Upoznao sam se sa tim šta je CRIS: sistem za evidenciju naučnog rada u kome su veze (ko je napisao koji rad, u kom je časopisu, koga citira) tačno zapisane u bazi.
- Napravio sam mali CRIS za istu oblast: iz OpenAlex-a sam učitao radove osam seed autora u SQLite bazu sa tabelama za radove, autore, časopise, ključne reči i citate.
- Dodao sam jednostavan web interfejs sa gotovim pitanjima (koautori, najveći časopisi, najcitiraniji radovi) i stranicama za autore, radove i časopise.
- Upoznao sam se sa pretragom po značenju: upit se pretvara u vektor i poredi sa vektorima zapisa u bazi.
- Upoznao sam se sa kosinusnom sličnošću kao merom po kojoj se rezultati rangiraju.
- Upoznao sam se sa vektorskom bazom (Chroma) i pretragom najbližih vektora, posebno za radove, autore, časopise i pojmove.
- Upoznao sam se sa FastAPI i Jinja za pravljenje jednostavne web stranice za pretragu.
- Proverio sam gde se mogu naći puni radovi: OpenAlex za svaki rad kaže da li je u otvorenom pristupu i daje link ka PDF-u kad postoji. Od 148 radova iz baze, 74 su u otvorenom pristupu, a 45 ima direktan PDF link (najviše Springer i J Neurosci). Ostali su zatvoreni, pa za njih ostaje samo apstrakt.
- Pronašao sam stranicu konferencije EMPG 2026 (Innsbruck), na kojoj je javno dostupan Book of Abstracts sa sažecima izlaganja, ali bez punih radova.
- Istražio sam kako embedding može da predstavi radove, autore, pojmove i časopise u jednom prostoru, gde se povezanost računa kao sličnost.

## Šta dalje

- Preuzeću PDF-ove za radove koji imaju direktan link (prvo njih 45), a kasnije probati i druge izvore (Unpaywall, Semantic Scholar, preprinte).
- PDF-ove i izvučen tekst čuvaću lokalno, van GitHub-a, zbog autorskih prava.
- Iz svakog PDF-a izvući ću tekst, izbaciti spisak literature, zaglavlja i brojeve strana, i podeliti ga na delove od oko 800 do 1000 tokena sa malim preklapanjem.
- Svaki deo pretvoriću u vektor i čuvati u posebnoj kolekciji. Za RAG su delovi teksta jedine stavke koje se pretražuju: autori, časopisi, pojmovi i zapisi radova sa apstraktom tu nisu potrebni. Uz svaki deo čuvaću samo odakle je (naslov rada i strana), da bi odgovor mogao da navede izvor.
- Za RAG pretragu: upit se pretvara u vektor, nalaze se najbliži delovi teksta iz svih radova, a jezički model na osnovu njih daje odgovor uz navođenje radova i strana.

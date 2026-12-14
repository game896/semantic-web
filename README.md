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
- Za RAG sam preuzeo pune tekstove istih 150 radova kao u glavnom projektu: svi poznati PDF linkovi iz OpenAlex-a i Semantic Scholar-a, redom dok jedan ne uspe. Preuzeto je 33; ostali nemaju slobodan pun tekst ili izdavač blokira automatsko preuzimanje. PDF-ovi se čuvaju lokalno, van GitHub-a.
- Iz PDF-ova izvlačim čist tekst po pasusima: bez zaglavlja, brojeva strana i redova, spiska literature i ligatura, uz pamćenje strane za svaku rečenicu.
- Tekst sam podelio na delove na dva načina, oba bez lomljenja rečenica i sa preklapanjem od 2 rečenice: fiksno do oko 4000 znakova (627 delova) i po pasusima (786 delova). Delovi su u tabeli chunk, da bi se kasnije uporedilo koji način daje bolje odgovore.
- Istražio sam kako embedding može da predstavi radove, autore, pojmove i časopise u jednom prostoru, gde se povezanost računa kao sličnost.

## Šta dalje

- Svaki deo pretvoriću u vektor i čuvati u posebnoj kolekciji. Za RAG su delovi teksta jedine stavke koje se pretražuju: autori, časopisi, pojmovi i zapisi radova sa apstraktom tu nisu potrebni. Uz svaki deo čuvaću samo odakle je (naslov rada i strana), da bi odgovor mogao da navede izvor.
- Za RAG pretragu: upit se pretvara u vektor, nalaze se najbliži delovi teksta iz svih radova, a jezički model na osnovu njih daje odgovor uz navođenje radova i strana.
- Delove oba načina embedovaću posebno, pa na istim pitanjima uporediti koji način daje bolje odgovore.

## Opcije za čuvanje

- Chroma: posebna vektorska baza. Prednost: gotova brza pretraga. Mana: nova zavisnost i druga baza.
- Izabrano: tekst delova čuvam u tabeli chunk u postojećoj SQLite bazi, a njihove vektore ću čuvati u Chromi.

## Opcije za chunk-ovanje

- Fiksna veličina: Prednost: najjednostavnije. Mana: seče usred rečenice.
- Po pasusima do granice veličine: Prednost: prirodne granice, ujednačena dužina. Mana: pasusi iz PDF-a nisu uvek tačni.
- Po odeljcima: Prednost: smisleni delovi. Mana: različite dužine, naslove je teško prepoznati.
- Semantičko: Prednost: tematski najčistije. Mana: skupo, embedding za svaku rečenicu.
- Izabrano: fiksna veličina, ali bez lomljenja rečenica, i po pasusima do granice veličine. Oba sa granicom od oko 4000 znakova i preklapanjem od 2 rečenice. Po odeljcima nisam radio jer se naslovi odeljaka iz PDF-a ne prepoznaju pouzdano, a semantičko jer traži previše embedding poziva.

# ARD Audiothek GraphQL API – Untersuchungsergebnisse

Stand: 2026-10-19 (Introspection + Live-Tests gegen den Endpunkt)

- **Endpoint:** `https://api.ardaudiothek.de/graphql`
- **Methode:** GET wie im bestehenden Code möglich, aber **POST mit JSON-Body ist sauberer**:
  ```json
  { "query": "...", "variables": { "id": "93556110", "offset": 0, "count": 160 } }
  ```
  Headers: `Content-Type: application/json`, `User-Agent` setzen. Introspection ist erlaubt.

## 1. Such-Endpunkt `search`

```graphql
search(query: String, offset: Int, limit: Int, type: SearchType, source: SourceSystem) -> SearchResult
```

- **`SearchType`:** `All | Items | ProgramSets | EditorialCollections | EditorialCategories`
- **`SourceSystem`:** `Hybrid | Postgres | Core | Playout` (Standard `Hybrid` reicht)
- **`SearchResult`:** `assets`, `items`, `shows`, `programSets`, `editorialCategories`,
  `editorialCollections`, `tracking` – jeweils Connections mit `totalCount` + `nodes`.

### Fallstricke (getestet)

- Bei `type: ProgramSets` liefert **nur** das Feld `programSets` Daten; das Feld `shows`
  gibt dann `null` zurück. `shows`/`assets` funktionieren nur bei `type: All`
  (analog `items` nur bei `type: Items`). Immer das zum `type` passende Feld selektieren.
- Pagination via `offset` + `limit` funktioniert.
- `totalCount` ist bei `type: All` / `type: Items` bei **300 gedeckelt** (keine echte
  Gesamtzahl). Bei `programSets` wirkte der Wert korrekt.

### Beispiel: Sendung per Name suchen (statt hardcoded ID)

```graphql
{ search(query: "Tatort", type: ProgramSets, limit: 3) {
    programSets { totalCount nodes { id title path numberOfElements } } } }
```

→ 26 Treffer, z. B. `"Tatort Kunst"` → id `94761280`,
`path = /sendung/tatort-kunst/urn:ard:show:22fd9a990b9bdd03/`.

### Beispiel: Episoden-Suche inkl. Audio-URLs

```graphql
{ search(query: "Tatort", type: Items, limit: 3) {
    items { totalCount nodes { id title duration
      programSet { id title } audios { downloadUrl } } } } }
```

Achtung: die `search`-Projection liefert **nicht** automatisch `allowDownload` /
`downloadUrl`-Details im gleichen Umfang wie der `programSet`-Episodes-Query.
Sinnvoll: Suche → id → bestehender Episodes-Query (siehe §4).

## 2. Alternative: Filter (Wildcard-Suche ohne `search`)

Connection-Felder `items(...)` und `programSets(...)` akzeptieren `filter` + `orderBy`
+ `first`/`last`/`offset`/`after`/`before`.

**`StringFilter`-Operatoren:**
`isNull`, `equalTo`, `notEqualTo`, `distinctFrom`, `in`, `notIn`,
`lessThan(OrEqualTo)`, `greaterThan(OrEqualTo)`,
`includes` / `notIncludes`, `includesInsensitive` / `notIncludesInsensitive`,
`startsWith` / `endsWith` (+ `…Insensitive`-Varianten),
`like` / `notLike` / `likeInsensitive` / `notLikeInsensitive` (`%`-Platzhalter),
`equalToInsensitive` – plus `and` / `or` / `not` zum Verknüpfen.

```graphql
{ programSets(first: 3, filter: { title: { includesInsensitive: "tatort" } }) {
    totalCount nodes { id title numberOfElements } } }
```

→ 10 Treffer (exakter als die Volltext-Suche mit 26 Treffern).

**`ItemFilter`** u. a.: `id`, `publishDate` (DatetimeFilter), `isPublished`, `itemType`,
`programSetId`, `title`, `titleWithoutNumber`, `episodeNumber`, `groupId`, `showId`,
`externalId`, `coreId`, `status` – geeignet für z. B. „alle Folgen seit Datum".

**`ProgramSetFilter`** u. a.: `id`, `title`, `synopsis`, `numberOfElements`,
`publicationServiceId`, `editorialCategoryId`, `coreId`, `externalId`, `feedUrl`.

**`ItemsOrderBy`-Enums (Auswahl):** `NATURAL`, `ID_ASC/DESC`, `PUBLISH_DATE_ASC/DESC`,
`TITLE_ASC/DESC`, `EPISODE_NUMBER_ASC/DESC`, `IS_PUBLISHED_ASC/DESC`.
(`ProgramSetsOrderBy` analog, nicht im Detail ausgelesen.)

## 3. Relevante Query-Felder (Auszug aus Introspection)

- `items(...)`, `programSets(...)` – Connections mit filter/orderBy/Pagination
- `item(id: ID!, disableRedirect: Boolean)`, `programSet(id: ID!)`,
  `programSetByCoreId`, `show(id: ID!)`
- `publicationServiceByTitle`, `publicationServiceBySlug`, `publicationServiceByCoreId`
- `groupings` / `grouping`, `editorialCollections`, `editorialCategories`,
  `editorialWidgets`, `categoriesToProgramSet`, `organizations`, `images`, `imageBinary`,
  `audioBinary`, `transcript`, `concept`, `config`
- `homescreen(id, source, limit)` und `sections(ids, source)` / `section(id, source)` –
  redaktionelle Curated-Sets
- `search(...)` (siehe §1), `isnumeric`, `jwt()`
- Account-Querys (vermutlich Auth nötig): `allEndUsers`, `endUser`, `bookmarkList`,
  `playlist`, `subscriptionList`

### Vollständige Query-Field-Liste

```
allEndUsers bookmarkList endUser playlist subscriptionList query nodeId node configs
editorialCategories editorialCollections editorialWidgets groupings
imagesCollectionsBinariesViews items organizations permanentLivestreams programSets
publicationServices audioBinary categoriesToProgramSet concept config editorialCategory
editorialCategoryBySophoraId editorialCategoryByCoreId editorialCollection
editorialCollectionByCoremediaId editorialCollectionByCoreId editorialWidget grouping
groupingByCoreId imageBinary imageCollection image item itemByCoreId organizationById
organization organizationByCoreId permanentLivestream permanentLivestreamByCoreId
programSet programSetByCoreId publicationService publicationServiceByTitle
publicationServiceByCoreId publicationServiceBySlug transcript debugShowGroups
editorialCategoriesByIds editorialCategoriesByIdsList editorialCollectionsByIds
editorialCollectionsByIdsList editorialWidgetsByIds editorialWidgetsByIdsList isnumeric
itemsByIds itemsByIdsList jsonbArray programSetsByIds programSetsByIdsList
publisherBySlug showsWithMapping showsWithMappingList audioBinaryByNodeId
categoriesToProgramSetByNodeId conceptByNodeId configByNodeId editorialCategoryByNodeId
editorialCollectionByNodeId editorialWidgetByNodeId groupingByNodeId imageBinaryByNodeId
imageCollectionByNodeId imageByNodeId itemByNodeId permanentLivestreamByNodeId
programSetByNodeId publicationServiceByNodeId transcriptByNodeId search homescreen show
eventLivestream section sections jwt
```

## 4. Bestehender Episodes-Query (funktioniert, POST-sauber formuliert)

Name: `ProgramSetEpisodesQuery($id: ID!, $offset: Int!, $count: Int!)`

```graphql
query ProgramSetEpisodesQuery($id: ID!, $offset: Int!, $count: Int!) {
  result: programSet(id: $id) {
    items(offset: $offset, first: $count, orderBy: PUBLISH_DATE_DESC,
          filter: { isPublished: { equalTo: true } }) {
      pageInfo { hasNextPage endCursor }
      nodes {
        id title publishDate summary duration path
        image { url url1X1 description attribution }
        programSet { id title path
          publicationService { title genre path organizationName } }
        audios { url downloadUrl allowDownload }
      }
    }
  }
}
variables: { "id": "93556110", "offset": 0, "count": 160 }
```

Hinweise:

- `count: 160` + `offset: 0` im bestehenden Code → **Pagination fehlt**, `pageInfo.hasNextPage`
  wird ausgewertet, aber nie weitergeschlagen. Sendungen mit >160 Folgen sind abgeschnitten.
- Zusätzlich nutzbar: `filter: { itemType: { notEqualTo: EVENT_LIVESTREAM } }`,
  `coreType`, `coreId`, `isPublished`, `tracking`, `audios { mimeType allowDownload }`.
- Audio-Quelle: `downloadUrl` bevorzugen, sonst `url`; `allowDownload` sollte geprüft werden.
  Beispieldomain: `https://podcast-mp3.dradio.de/podcast/...mp3`.

## 5. Umsetzungsideen für `soundsdownloader.py`

1. **Show-Suche statt IDs:** CLI-Argument (Name) → `search(type: ProgramSets)` → `id` →
   bestehender Episodes-Query. `shows = ['93556110', …` wird zu einer Liste von Namen.
2. **Suche + Episoden-Query kombinieren:** `search` für id-Findung, `programSet(id:)` für
   die vollständigen Audio-Felder (`downloadUrl`, `allowDownload`).
3. **`search` vs. `filter`:** `search` = Volltext mit Ranking → „finde die Sendung";
   `filter` = exakter Titel-Treffer → „alle Titel, die X enthalten".
4. **Client bauen:** eine Funktion `graphql(query, variables)` per `urllib.request` POST
   mit JSON, Timeout, Status- und `errors`-Check, `User-Agent` – Query-Konstanten statt
   manuell prozentkodierter GET-Strings.
5. **Mögliche CLI:**
   `soundsdownloader.py search "Polizeifunk"` (nur anzeigen) ·
   `soundsdownloader.py download "Polizeifunk"` (Suche + Download) ·
   `soundsdownloader.py download --id 93556110` (direkt, rückwärtskompatibel)

## 6. Offene Punkte

- `EditorialCategoriesConnection` / `EditorialCollectionsConnection`-Felder nicht ausgelesen.
- `programSets`-`orderBy`-Enum nicht im Detail ausgelesen.
- `pageInfo`-Struktur der `search`-Connections geprüft? (bei `programSet.items` vorhanden)
- Auth-bezogene Felder (`jwt`, `bookmarkList`, `subscriptionList`) ungetestet.
- Rate-Limits / Drosselung der API nicht bekannt.

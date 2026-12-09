# Historical Hydrology Research Reconnaissance
## The Invisible River: DC's Hidden Hydrology

**Status:** Preliminary source investigation — no digitizing performed  
**Date:** December 2026

---

## 1. Objective

Identify primary and secondary sources documenting Washington DC's historical
waterways — particularly streams, creeks, wetlands, and shorelines that were
buried, piped, filled, diverted, or otherwise altered during the city's
development between c. 1800 and 1950.

This document does not create new spatial data. It identifies sources,
assesses their accessibility, and recommends a reconstruction approach.

---

## 2. Principal Historical Waterways

The following waterways are the primary subjects of historical investigation:

### 2.1 Tiber Creek

**Historical significance:** The largest and most historically significant
buried waterway in DC. A tributary of the Potomac River that once entered
the river near what is now the foot of Capitol Hill. Drained a large portion
of the city center including the area around the Capitol building, the Mall,
and the northern wards.

**Key history:**
- Pre-colonization: Called "Goose Creek" by L'Enfant in early plans
- Renamed "Tiber Creek" in early Federal period
- Used as a receiving waterway for early city drainage
- Major flooding episodes throughout the 19th century
- Washington Canal (1815) followed its alignment from Capitol Hill to the river
- Progressively enclosed: primarily 1870s–1880s under the Board of Public Works
- Now flows entirely underground, discharging through combined sewer outfalls
- Former alignment corresponds approximately to present-day Constitution Avenue NW

**Available evidence:**
- L'Enfant Plan (1791): shows the creek and proposed canal
- Andrew Ellicott surveys (1792–1793)
- Multiple 19th-century USGS and Army Engineer maps
- Boschke Map of 1861: detailed hydrographic features
- 1878–1890 USGS topographic maps (pre- and post-burial)

### 2.2 James Creek

**Historical significance:** A tributary of the Anacostia River draining the
area south of Capitol Hill, including what is now the Southwest waterfront
district. Bordered extensive tidal flats and marshland.

**Key history:**
- Drained the low-lying area south and east of the Capitol
- Used as a channel for the Washington Arsenal
- James Creek Canal built in the 1820s following this alignment
- Filled and culverted during late 19th and early 20th century
- Area now largely developed; former alignment under I-395 and SW freeway

### 2.3 Goose Creek / Four Mile Run

**Historical significance:** Drains what is now the Potomac Yard area in
Alexandria/Arlington, VA. The northern branch ("Goose Creek" in some references)
contributed to the Tiber Creek drainage system above Georgetown.

**Note:** "Goose Creek" is used in historical literature to refer to both a
tributary in the Tiber watershed and the lower Potomac reach. These should not
be conflated.

### 2.4 Foundry Branch

**Historical significance:** A tributary of the Potomac River entering near
the Georgetown waterfront. The valley is partially preserved as Foundry Branch
Park / Battery Kemble Park in northwest DC.

**Current status:** Still flows as a surface stream through parkland in upper
sections; culverted near the Potomac. One of the few DC waterways with a
partially intact natural channel.

**Note:** Foundry Branch represents a partly preserved rather than fully buried
waterway — a useful transitional case for the project.

### 2.5 Rock Creek Tributaries

**Historical significance:** Rock Creek itself is largely preserved, but many
small tributaries that formerly entered it through natural valleys have been
culverted or piped. These include:

- Broad Branch: largely preserved in upper section; culverted below Oregon Avenue
- Pinehurst Branch: culverted below Bingham Drive
- Luzon Branch: culverted
- Piney Branch: largely culverted south of Piney Branch Road

---

## 3. Sources Investigated

### 3.1 USGS Historical Topographic Map Collection (HTMC)

**URL:** https://ngmdb.usgs.gov/topoview/viewer/  
**Access:** Free public download  
**Coverage:** USGS topographic maps 1884–2006  
**Relevant maps for DC:**
- Washington DC 7.5-minute quadrangle: multiple editions 1888, 1892, 1901, 1917, 1945, etc.
- Georgetown 7.5-minute quadrangle
- Alexandria quadrangle (for context)

**Assessment:** HIGH VALUE. The USGS maps from 1884–1920 show stream channels
that were later buried or culverted. The 1892 and 1901 editions are particularly
useful for documenting pre-urban conditions. Maps are georeferenced GeoTIFF files
that can be loaded directly into QGIS as raster overlays without additional
georeferencing work.

**How to access:**
1. Navigate to https://ngmdb.usgs.gov/topoview/viewer/
2. Zoom to DC area
3. Click on the quadrangle; select a year
4. Download as GeoTIFF (georeferenced) or JPG
5. GeoTIFF files can be loaded directly in QGIS

**Specific useful editions:**
- Washington DC quad, 1892 (1:62,500): shows Tiber Creek before full enclosure
- Washington DC quad, 1901 (1:62,500): transitional period
- Washington DC quad, 1945 (1:24,000): post-enclosure, useful for comparison
- Georgetown quad, 1892: shows Rock Creek tributaries

### 3.2 Library of Congress Maps Division

**URL:** https://www.loc.gov/maps/  
**Access:** Public (web browsing freely available; direct URL access may return 403)  
**Coverage:** Historical maps of DC from 1791 through 20th century

**Key items to investigate:**
- L'Enfant Plan (1791): original city plan showing proposed and existing water features
- Andrew Ellicott revision (1792): corrected hydrographic survey
- Benjamin Latrobe survey map of Washington DC (c. 1800)
- Boschke Topographical Map of the District of Columbia (1861, 1:31,680):
  Highly detailed map showing drainage and topography pre-Civil War
- Army Corps of Engineers survey maps (various, 1860s–1890s)
- Baist's Real Estate Atlas of the District (various editions 1880s–1920s)
- Sanborn Fire Insurance Maps (1888–1950s): show built environment;
  note where maps show drainage features or water hazards

**Assessment:** HIGH VALUE but requires manual web browsing; direct API access
not available in this reconnaissance. The Boschke map (1861) is particularly
cited in historical literature as the best pre-burial topographic record.

**Research method for next phase:** Use the LOC online catalog and digital
collections browser at loc.gov/maps. Identify and download high-resolution
scans for the Boschke map and 1891–1892 period maps.

### 3.3 David Rumsey Map Collection

**URL:** https://www.davidrumsey.com/  
**Access:** Free public browsing; some maps available for download  
**Coverage:** Very large historical map collection including DC

**DC-relevant items likely present:**
- 19th century city maps showing drainage
- Pre-bureau of standards topographic surveys
- Sanborn maps

**Assessment:** MEDIUM VALUE for this project; LOC likely has better coverage
of DC municipal maps. Worth checking for maps not in LOC.

### 3.4 DC Office of Planning / DC Archives

**URL:** https://planning.dc.gov/ and https://archives.dc.gov/  
**Coverage:** Municipal engineering records, survey plats, infrastructure records

**Potentially relevant holdings:**
- Engineering drawings for Washington Canal
- Drainage improvement plans (Board of Public Works, 1870s)
- Sewer atlas maps (various decades)
- Street opening and grading surveys

**Assessment:** HIGH VALUE if accessible. Municipal engineering records often
contain the most authoritative documentation of buried infrastructure.
Requires direct inquiry or in-person research; not accessible through automated
web download in this phase.

### 3.5 DC Public Library Washingtoniana Division

**URL:** https://www.dclibrary.org/collections/washingtoniana  
**Coverage:** DC history, local history, historical photographs, Sanborn maps

**Assessment:** MEDIUM VALUE for maps; possibly HIGH VALUE for photographs showing
former landscape and waterways. Requires in-person or coordinated access.

### 3.6 National Archives

**URL:** https://www.archives.gov/  
**Coverage:** Federal records including Army Corps of Engineers, DC Commissioners records

**Potentially relevant:**
- Army Corps of Engineers drainage improvement surveys
- 1877 Improvement of the Potomac records (canal and river modification)
- Washington Canal records (1815–1870s)

**Assessment:** HIGH VALUE for federal infrastructure history. Requires research visit
or NARA catalog search. Record Group 77 (Army Corps) is the starting point.

### 3.7 OpenData DC — Historical Layers

**URL:** https://opendata.dc.gov/  
**Result of search for "historical stream waterway buried":** No relevant GIS
layers found. DC GIS does not appear to publish a historical hydrography layer.

**Assessment:** No historical waterway GIS layer identified on DC Open Data.
The existing hydrography layers (downloaded in Phase 1) represent the current
drainage network, not historical alignments.

### 3.8 Academic and Government Publications

**Key published sources identified:**
1. Gutheim, Frederick (1977). *Worthy of the Nation: The History of Planning for the
   National Capital.* Smithsonian. Contains description of Tiber Creek and its filling.
2. Kohler, Sue A. and Jeffrey R. Carson (1987). *Sixteenth Street Architecture.*
   Commission of Fine Arts. Incidental historical drainage references.
3. Hahn, Thomas F. (1984). *The Chesapeake and Ohio Canal: Pathway to the Nation's
   Capital.* Contains discussion of canal construction and waterway modification.
4. USGS Open-File Report on the history of the Washington City Canal (various authors).
5. National Capital Planning Commission has published various reports referencing
   historical drainage.

**Assessment:** These sources provide narrative context but not spatial data.
Obtaining GIS-compatible data requires extracting or digitizing from map sources.

### 3.9 Existing Digital Reconstructions

**Tiber Creek digitized alignments:** A search of available GIS repositories
(DC Open Data, data.gov, USGS) did not locate a publicly available authoritative
GIS layer of Tiber Creek's historical alignment. Some local history projects and
university dissertations have produced partial reconstructions, but none were
identified as downloadable public GIS layers in this reconnaissance.

**Assessment:** No authoritative digitized historical waterway layer found. This
is a gap that the project could address, but it requires significant research
and digitization work.

---

## 4. Potential Use in QGIS

### Immediate (available now):

**USGS Historical Topos as georeferenced overlays:**
- Download GeoTIFF editions (1892, 1901) from TopoView
- Load as raster layers in QGIS
- Use transparency to overlay against modern basemaps
- Compare stream positions between historical and modern layers

**Modern hydrography comparison:**
- Use the downloaded DC hydrography and NHD layers
- Identify locations where NHD/DC streams show no surface water
  but topographic context suggests former drainage

**Flow accumulation terrain analysis:**
- The USGS StreamStats flow accumulation raster shows drainage
  patterns informed by the stormwater pipe network
- Valley corridors visible in the DEM (and hillshade) may correspond
  to buried stream valleys — but this is a hypothesis requiring
  corroboration from historical maps, not independent evidence

### Requires Additional Work:

**Georeferencing non-GeoTIFF historical maps:**
- If Boschke (1861) is downloaded as a JPG scan, it requires manual
  georeferencing in QGIS using the Georeferencer plugin
- Estimated effort: 2–4 hours per map for experienced GIS user
- Suggested procedure in Phase 2 documentation

---

## 5. Data Gaps

| Gap | Priority | Notes |
|---|---|---|
| Authoritative digitized Tiber Creek alignment | High | No public GIS layer found |
| Digitized James Creek alignment | High | No public GIS layer found |
| Historical wetlands and tidal flats (pre-1850) | High | No public GIS layer found |
| Historical Potomac shoreline changes | Medium | Partial data may exist in Army Corps records |
| Boschke 1861 map (georeferenced) | High | Available as scan at LOC; not yet as GeoTIFF |
| DC Sewer Atlas historical editions | Medium | Available through DC Archives (manual retrieval) |

---

## 6. Recommended Reconstruction Approach

### Phase 2a — Map download and overlay (immediate next step)

1. Download USGS Historical Topo GeoTIFFs (1892, 1901) from TopoView
2. Load as raster overlays in QGIS against modern base
3. Visually document locations of streams visible on historical maps
   that do not appear in modern DC hydrography

### Phase 2b — Targeted digitizing (1–2 weeks of work)

1. Download Boschke (1861) map scan from LOC
2. Georeference using QGIS Georeferencer plugin (control points from
   street intersections and permanent landmarks)
3. Digitize principal stream channels visible on the map
4. Attribute each feature per the schema below (§7)

### Phase 2c — Municipal records (ongoing)

1. Contact DC Archives for drainage improvement plans
2. Request relevant Army Corps records through NARA
3. Cross-reference with academic sources

---

## 7. Recommended Historical Layer Schema

Future historical waterway features should use this attribute schema to
preserve provenance and distinguish confidence levels:

| Field | Type | Description |
|---|---|---|
| `feature_id` | UUID | Unique feature identifier |
| `feature_name` | Text | Commonly used name (e.g., "Tiber Creek") |
| `feature_type` | Text | Creek, Canal, Wetland, Shoreline, Tributary |
| `drainage_status` | Text | Buried, Piped, Culverted, Diverted, Filled, Intact, Partly_intact, Unknown |
| `approx_burial_date` | Integer | Approximate year of burial/filling (NULL if unknown) |
| `source_id` | Text | Reference to source catalog entry |
| `source_date` | Integer | Year of source map/document |
| `reconstruction_method` | Text | Digitized_from_map, Interpolated, Modeled, Literature |
| `confidence` | Text | High, Medium, Low, Speculative |
| `notes` | Text | Free-text annotation |

**Rule:** No feature should be mapped with higher positional confidence
than its source evidence supports. A creek alignment digitized from a
1:62,500 map should not be presented as a precise sub-meter alignment.
Generalized buffers or uncertainty bands are preferable to false precision.

Historical features must be clearly distinguished from modern surveyed
waterways in both symbology and data schema.

---

## 8. Prioritized Research Tasks

| Priority | Task | Effort estimate |
|---|---|---|
| 1 | Download USGS Historical Topo GeoTIFFs (1892, 1901) for DC | 1 hour |
| 2 | Load historical topos as QGIS overlay against modern layers | 1 hour |
| 3 | Download Boschke (1861) map from LOC | 1 hour (web browsing) |
| 4 | Georeference Boschke map in QGIS | 3–4 hours |
| 5 | Digitize Tiber Creek alignment from Boschke and 1892 topo | 4–8 hours |
| 6 | Digitize James Creek from same sources | 2–4 hours |
| 7 | Contact DC Archives for sewer atlas and drainage plans | 1 hour (email inquiry) |
| 8 | Search NARA RG77 for Army Corps DC drainage surveys | 2–4 hours |
| 9 | Review academic literature (Gutheim, National Capital Planning) | 4–8 hours |
| 10 | Assess Rock Creek tributary culverting history from modern field knowledge | 2 hours |

---

*This document constitutes a preliminary reconnaissance. No historical spatial data
was digitized during this phase. All described source locations are for investigation
in subsequent project phases.*

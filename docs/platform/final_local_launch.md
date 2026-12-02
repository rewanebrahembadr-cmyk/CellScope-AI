# Private local launch and historical KNN import

In the existing private checkout, set CELLSCOPE_DB_PASSWORD,
CELLSCOPE_DATABASE_URL (host db, PostgreSQL database cellscope), and
CELLSCOPE_RESEARCH_TOKEN and a separate CELLSCOPE_IMPORT_TOKEN in your local environment. Then run:

~~~bash
docker compose -f platform/compose.yml up --build
python platform/api/import_artifact.py /private/path/catalog_artifact.json
~~~

Open http://127.0.0.1:3000/workspace?demo=1 and provide the research token
under **Internal access**. The API listens on loopback port 8100. The offline
HTML opens directly in Chrome and uses the supplied precomputed cosine result.

## Historical Chemical KNN serving

Import the separately supplied private serving JSON:

~~~bash
python platform/api/import_artifact.py /private/path/CellScope-Historical-KNN-Serving.json
~~~

Open the authenticated workspace and choose **Open historical KNN demonstration**.
The historical mode uses frozen compound fingerprints and conflict masks, kth
ties and similarity-weighted sums, with the original denominator epsilon.
Evaluation uses seeded random ties. The saved test presentation preserves the
archived order for score-equivalent ties because host NumPy did not reproduce
that order. The independently reviewed mode remains a separate gate.

To regenerate the serving artifact from the private source ZIP, install the API
requirements plus pandas and pyarrow in a private environment:

~~~bash
python platform/api/export_historical_knn.py /private/path/CellScope_KNN_Original_Sources_Internal.zip /private/path/historical-knn.json
~~~

Keep the archive and both generated JSON serving banks outside Git.

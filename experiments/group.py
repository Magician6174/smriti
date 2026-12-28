"""One live embedding batch, no chat requests and no database writes."""
from extract import key
from memory import suggest

# These expectations are held outside the embedding request.
CASES = {
    "मुझे सुबह टहलना पसंद है।": "prefers",
    "सुबह की सैर मुझे अच्छी लगती है।": "prefers",
    "मेरा चश्मा मेज़ पर रखा है।": "located_at",
    "मेरी ऐनक दराज़ में है।": "located_at",
    "मोहन जी मेरी बेटी के ससुर हैं।": None,
    "कुंडी सोमवार को लगाएँगे।": None,
}


if __name__ == "__main__":
    labels = suggest(list(CASES), key())
    for phrase, expected in CASES.items():
        print("PASS" if labels[phrase] == expected else "FAIL", phrase,
              "expected", expected, "got", labels[phrase])

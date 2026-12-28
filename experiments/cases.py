"""Synthetic evaluation data. Only text and context are sent to the model."""
from dataclasses import dataclass, field


@dataclass
class Case:
    name: str
    text: str
    expected: list[dict]
    context: dict = field(default_factory=dict)
    operations: list | None = None
    recall: tuple = ()


def one(name, text, context=None, operations=None, recall=(), **checks):
    return Case(name, text, [checks], context or {}, operations, recall)


LOANS = {"L1": "रमेश loan", "L2": "सुरेश loan"}
RETURN = "उसने बाकी पैसे भी लौटा दिए।"
PLACES = {"A": "क्लिनिक", "B": "शादी का हॉल"}
CASES = [
    one("location", "शायद मेरी चाबी अलमारी में है।", modality="uncertain", mentions=["चाबी", "अलमारी"]),
    one("family", "मोहन जी मेरी बेटी के ससुर हैं।", mentions=["मोहन", "बेटी"]),
    one("place", "वहाँ कल जाना है।", {"targets": PLACES}, [], mentions=["वहाँ"],
        unresolved=True, target_id=None, time_text="कल"),
    Case("tasks", "कब्ज़ा बदल दिया। कुंडी सोमवार को लगाएँगे।",
         [dict(target_id="H", time="past"), dict(target_id="B", time="future", time_text="सोमवार")],
         {"targets": {"H": "कब्ज़ा बदलना", "B": "कुंडी लगाना"}}),
    one("visit", "गेट वाले आए थे।", mentions=["गेट वाले"], time="past"),
    one("preference", "पिताजी को बिना चीनी की चाय पसंद है।", mentions=["पिताजी", "चाय"]),
    one("invitation", "रविवार को पूरे परिवार को शादी में बुलाया है।", mentions=["परिवार"], time_text="रविवार"),
    one("personal", "I want to read every morning.", modality="intended", time_text="every morning"),
    one("recurring", "हर महीने की पाँच तारीख को पौधों में खाद डालने की याद दिलाना।", intent="request"),
    one("conditional", "अगर बारिश हुई तो हम घर पर रहेंगे।", modality="conditional", time="future"),
    one("absence", "डॉक्टर आज क्लिनिक में नहीं बैठेंगे।", polarity="negative", time_text="आज"),
    one("home", "मेरा घर कहाँ है?", {"targets": {"A": "घर का पता"}}, [], ("A",), intent="question"),
    one("errand", "दूध ले आया।", {"targets": {"M": "दूध लाना"}}, [(0, "close")], target_id="M"),
    one("assistant", "क्या तुमने मुझे याद दिलाया था?", operations=[], intent="question"),
    one("forget", "मेरी पुरानी साइकिल वाली बात भूल जाओ।", {"targets": {"S": "पुरानी साइकिल"}},
        [(0, "forget")], intent="request", target_id="S"),
    one("change", "Meeting Tuesday nahi, Wednesday ko hai.", {"targets": {"E": "Meeting Tuesday"}},
        intent="correction", target_id="E"),
    one("unknown", RETURN, operations=[], mentions=["उसने"], target_id=None, unresolved=True),
    one("ambiguous", RETURN, {"targets": LOANS}, [], mentions=["उसने"], target_id=None, unresolved=True),
    one("focused", RETURN, {"targets": LOANS, "focus": "L1"}, [(0, "update")],
        mentions=["उसने"], target_id="L1"),
    one("recall", "क्या मैंने पैसे दिए थे?", {"pending": {"N1": RETURN}}, [], ("N1",), intent="question"),
    one("denied", "रमेश ने पैसे वापस नहीं किए।", {"targets": LOANS}, [], polarity="negative", target_id="L1"),
    one("hinglish", "Ramesh ne 300 rupees wapas kar diye.", {"targets": {"L1": "Ramesh loan"}},
        [(0, "update")], mentions=["Ramesh", "300"], target_id="L1"),
    one("correction", "मैंने 500 नहीं, 1500 दिए थे।", {"targets": {"P": "payment"}, "focus": "P"},
        intent="correction", mentions=["1500"], target_id="P"),
]

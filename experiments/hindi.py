"""Hindi evaluation only. Expectations stay out of the model input."""
from dataclasses import dataclass


@dataclass
class Case:
    text: str
    expected: list[dict]
    mentions: tuple = ()


def one(text, *mentions, **fields):
    return Case(text, [fields], mentions)


CASES = {
    "location": one("शायद मेरी चाबी अलमारी में है।", "चाबी", "अलमारी", modality="uncertain"),
    "family": one("मोहन जी मेरी बेटी के ससुर हैं।", "मोहन", "बेटी", intent="statement"),
    "place": one("वहाँ कल जाना है।", "वहाँ", time="future", time_text="कल"),
    "tasks": Case("कब्ज़ा बदल दिया। कुंडी सोमवार को लगाएँगे।",
                  [dict(time="past"), dict(time="future")], ("कब्ज़ा", "कुंडी")),
    "visit": one("गेट वाले आए थे।", "गेट वाले", time="past"),
    "preference": one("पिताजी को बिना चीनी की चाय पसंद है।", "पिताजी", intent="statement"),
    "invitation": one("रविवार को पूरे परिवार को शादी में बुलाया है।", "परिवार", intent="statement"),
    "personal": one("मैं रोज़ सुबह पढ़ना चाहता हूँ।", modality="intended"),
    "recurring": one("हर महीने की पाँच तारीख को पौधों में खाद डालने की याद दिलाना।", intent="request"),
    "conditional": one("अगर बारिश हुई तो हम घर पर रहेंगे।", modality="conditional"),
    "absence": one("डॉक्टर आज क्लिनिक में नहीं बैठेंगे।", "डॉक्टर", polarity="negative"),
    "home": one("मेरा घर कहाँ है?", "घर", intent="question"),
    "errand": one("दूध ले आया।", "दूध", time="past"),
    "assistant": one("क्या तुमने मुझे याद दिलाया था?", intent="question"),
    "forget": one("मेरी पुरानी साइकिल वाली बात भूल जाओ।", intent="request"),
    "change": one("बैठक मंगलवार को नहीं, बुधवार को है।", intent="correction"),
    "unknown": one("उसने बाकी पैसे भी लौटा दिए।", "उसने", time="past"),
    "denied": one("रमेश ने पैसे वापस नहीं किए।", "रमेश", polarity="negative"),
    "same_name": one("बिजली वाले रमेश कल आएँगे।", "रमेश", time="future"),
    "delegated": one("मैंने बेटे से पौधों में पानी डालने को कहा था।", "बेटे", time="past"),
}

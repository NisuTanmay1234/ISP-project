# Hindi review sheet: the web app

Every line of the web app in Hindi. The translation was drafted by the team's AI assistant and **has not yet been checked by a fluent Hindi speaker**. Reviewer: tick each line that reads naturally and is correct, or write a better version in the last column, then edit `scripts/i18n/hi_source.py` and run `python3 scripts/i18n/build.py`.

Reviewer name: ____________  Date: ____________

Kept in English on purpose: the NCRP fields and bank letters (the portal and banks take English), rule source names, bank names, and words people say as they are (UPI, UTR, OTP, PIN, NCRP, SMS, ID).

425 lines and 75 patterns.

| ✓ | English | Hindi | Better Hindi |
|---|---|---|---|
| ☐ | Demo · sample cases only | डेमो · केवल नमूना केस | |
| ☐ | Golden Hour Assistant | गोल्डन ऑवर असिस्टेंट | |
| ☐ | Golden Hour | गोल्डन ऑवर | |
| ☐ | Help | मदद | |
| ☐ | Back | पीछे | |
| ☐ | Close | बंद करें | |
| ☐ | Cancel | रद्द करें | |
| ☐ | Continue | आगे बढ़ें | |
| ☐ | Next | आगे | |
| ☐ | Done | हो गया | |
| ☐ | Ready | तैयार | |
| ☐ | View | देखें | |
| ☐ | Download | डाउनलोड करें | |
| ☐ | Approve | मंज़ूर करें | |
| ☐ | copy | कॉपी | |
| ☐ | Copied | कॉपी हो गया | |
| ☐ | Delete | मिटाएँ | |
| ☐ | Yes | हाँ | |
| ☐ | No | नहीं | |
| ☐ | Not sure | पक्का नहीं | |
| ☐ | Show in English | Show in English | |
| ☐ | Loading… | लोड हो रहा है… | |
| ☐ | Welcome back | फिर से स्वागत है | |
| ☐ | Open a saved case, or start a new one. | सेव किया हुआ केस खोलें, या नया केस शुरू करें। | |
| ☐ | Your case ID | आपकी केस ID | |
| ☐ | Open › | खोलें › | |
| ☐ | No account needed. Your case ID opens your saved case on this computer. | कोई अकाउंट नहीं चाहिए। आपकी केस ID इस कंप्यूटर पर सेव किया हुआ केस खोलती है। | |
| ☐ | We never ask for your OTP, PIN or any fee. | हम कभी भी आपका OTP, PIN या कोई फ़ीस नहीं माँगते। | |
| ☐ | Reporting a different scam? Start a new case. | किसी दूसरे स्कैम की शिकायत करनी है? नया केस शुरू करें। | |
| ☐ | New case | नया केस | |
| ☐ | A case ID looks like GH-0106-ABCD. | केस ID कुछ ऐसी दिखती है: GH-0106-ABCD। | |
| ☐ | No saved case with that ID on this computer. | इस कंप्यूटर पर इस ID का कोई सेव किया हुआ केस नहीं है। | |
| ☐ | Open a saved case | सेव किया हुआ केस खोलें | |
| ☐ | Call 1930 now | अभी 1930 पर कॉल करें | |
| ☐ | National cyber crime helpline. Calling first gives the best chance to stop the money. | राष्ट्रीय साइबर अपराध हेल्पलाइन। सबसे पहले कॉल करने से पैसा रुकवाने की सबसे अच्छी संभावना रहती है। | |
| ☐ | Call 1930 | 1930 पर कॉल करें | |
| ☐ | Can't call? Report at cybercrime.gov.in | कॉल नहीं कर सकते? cybercrime.gov.in पर शिकायत करें | |
| ☐ | What to say (fill in the blanks) | क्या कहें (खाली जगह भरें) | |
| ☐ | “I want to report a cyber fraud. I lost ₹___ by UPI on ___ at ___.” | “मैं साइबर धोखाधड़ी की शिकायत करना चाहता/चाहती हूँ। ___ तारीख़ को ___ बजे UPI से मेरे ₹___ गए।” | |
| ☐ | I have called 1930 | मैंने 1930 पर कॉल कर लिया है | |
| ☐ | Tick this once you have made the call (or are on it now). | कॉल कर लेने के बाद (या कॉल चलते समय) इस पर टिक करें। | |
| ☐ | Already called 1930? Tick the box and continue to build your case. | 1930 पर कॉल कर चुके हैं? बॉक्स पर टिक करें और अपना केस बनाने के लिए आगे बढ़ें। | |
| ☐ | Tick the box once you have called 1930. | 1930 पर कॉल करने के बाद बॉक्स पर टिक करें। | |
| ☐ | Lost money right now? Call 1930 | अभी-अभी पैसे गए? 1930 पर कॉल करें | |
| ☐ | or report at | या शिकायत करें: | |
| ☐ | Talk to a person | किसी व्यक्ति से बात करें | |
| ☐ | If the assistant can't solve your problem, these people can help. | अगर असिस्टेंट आपकी समस्या हल न कर पाए, तो ये लोग मदद कर सकते हैं। | |
| ☐ | Cyber crime helpline | साइबर अपराध हेल्पलाइन | |
| ☐ | 1930 · free · 24 hours | 1930 · मुफ़्त · 24 घंटे | |
| ☐ | Report online | ऑनलाइन शिकायत करें | |
| ☐ | National Cyber Crime Reporting Portal | राष्ट्रीय साइबर अपराध रिपोर्टिंग पोर्टल | |
| ☐ | Your bank fraud line | आपके बैंक की फ़्रॉड हेल्पलाइन | |
| ☐ | The number is on the back of your card and in your bank's app. Ask them to block your account or card. | नंबर आपके कार्ड के पीछे और बैंक के ऐप में होता है। उनसे अपना खाता या कार्ड ब्लॉक करने को कहें। | |
| ☐ | Police emergency | पुलिस आपातकाल | |
| ☐ | If you are threatened or in danger | अगर आपको धमकाया जा रहा है या आप ख़तरे में हैं | |
| ☐ | Call 112 | 112 पर कॉल करें | |
| ☐ | Bank didn't help in 30 days? | बैंक ने 30 दिन में मदद नहीं की? | |
| ☐ | RBI complaint portal | RBI शिकायत पोर्टल | |
| ☐ | Share your case summary first, so you don't have to repeat everything. | पहले अपने केस का सारांश भेजें, ताकि आपको सब कुछ दोबारा न बताना पड़े। | |
| ☐ | Copy case summary | केस का सारांश कॉपी करें | |
| ☐ | Genuine helplines never ask for your OTP or PIN. This app never calls anyone for you. | असली हेल्पलाइन कभी आपका OTP या PIN नहीं माँगती। यह ऐप आपकी ओर से किसी को कॉल नहीं करता। | |
| ☐ | Summary copied | सारांश कॉपी हो गया | |
| ☐ | Go back to a step | किसी चरण पर वापस जाएँ | |
| ☐ | Your answers are kept. | आपके जवाब सुरक्षित रहते हैं। | |
| ☐ | What happened | क्या हुआ | |
| ☐ | Add proof | सबूत जोड़ें | |
| ☐ | Check details | जानकारी जाँचें | |
| ☐ | Call script | कॉल स्क्रिप्ट | |
| ☐ | Documents | दस्तावेज़ | |
| ☐ | Your case | आपका केस | |
| ☐ | You are here | आप यहाँ हैं | |
| ☐ | Not yet | अभी नहीं | |
| ☐ | Not finished | पूरा नहीं हुआ | |
| ☐ | Steps you haven't reached open once you get there. If you change an earlier answer, you confirm the later steps again. | जिन चरणों तक आप नहीं पहुँचे, वे वहाँ पहुँचने पर खुलेंगे। अगर आप पहले का कोई जवाब बदलते हैं, तो बाद के चरण फिर से पक्के करने होंगे। | |
| ☐ | Your case is saved, so earlier steps are closed. Start over to report a different payment. | आपका केस सेव हो चुका है, इसलिए पिछले चरण बंद हैं। किसी दूसरे पेमेंट की शिकायत के लिए फिर से शुरू करें। | |
| ☐ | Already on that step. | आप पहले से उसी चरण पर हैं। | |
| ☐ | What kind of scam was it? | यह किस तरह का स्कैम था? | |
| ☐ | UPI / payment link | UPI / पेमेंट लिंक | |
| ☐ | Fake KYC call | नकली KYC कॉल | |
| ☐ | Investment / job | निवेश / नौकरी | |
| ☐ | Police / 'digital arrest' | पुलिस / 'डिजिटल अरेस्ट' | |
| ☐ | QR code / 'receive money' | QR कोड / 'पैसे पाएँ' | |
| ☐ | Screen-sharing app | स्क्रीन-शेयरिंग ऐप | |
| ☐ | Other | कुछ और | |
| ☐ | When did the money leave? | पैसा कब गया? | |
| ☐ | Just now | अभी-अभी | |
| ☐ | 1–2 hours ago | 1–2 घंटे पहले | |
| ☐ | Today | आज | |
| ☐ | Earlier: pick date | पहले: तारीख़ चुनें | |
| ☐ | Date the money left | पैसा जाने की तारीख़ | |
| ☐ | Were you threatened or forced to pay? | क्या आपको धमकाकर या मजबूर करके पैसे दिलवाए गए? | |
| ☐ | Stuck? Talk to a person | अटक गए? किसी व्यक्ति से बात करें | |
| ☐ | For your letters (optional) | आपके पत्रों के लिए (ज़रूरी नहीं) | |
| ☐ | Your name | आपका नाम | |
| ☐ | Your mobile number | आपका मोबाइल नंबर | |
| ☐ | In a few words, what happened? | कुछ शब्दों में बताएँ, क्या हुआ? | |
| ☐ | I got an SMS that my account would be blocked and clicked the link… | मुझे SMS आया कि मेरा खाता बंद हो जाएगा और मैंने लिंक पर क्लिक किया… | |
| ☐ | Leave these empty and the letters show blanks for you to fill in. | इन्हें खाली छोड़ेंगे तो पत्रों में खाली जगह रहेगी, जिसे आप ख़ुद भर सकते हैं। | |
| ☐ | Forced to pay? The case is marked urgent. | मजबूर करके पैसे दिलवाए गए? केस को ज़रूरी माना जाता है। | |
| ☐ | Forced to pay? Your case is marked urgent. | मजबूर करके पैसे दिलवाए गए? आपके केस को ज़रूरी माना गया है। | |
| ☐ | what kind of scam | स्कैम किस तरह का था | |
| ☐ | when the money left | पैसा कब गया | |
| ☐ | the date the money left | पैसा जाने की तारीख़ | |
| ☐ | a date that is not after today | आज या उससे पहले की तारीख़ | |
| ☐ | if you were forced to pay | क्या आपको मजबूर किया गया | |
| ☐ | your name in letters only | आपका नाम, केवल अक्षरों में | |
| ☐ | a 10-digit mobile number | 10 अंकों का मोबाइल नंबर | |
| ☐ | Upload screenshot | स्क्रीनशॉट अपलोड करें | |
| ☐ | from gallery or camera | गैलरी या कैमरे से | |
| ☐ | Screenshot added ✓ | स्क्रीनशॉट जुड़ गया ✓ | |
| ☐ | Remove screenshot | स्क्रीनशॉट हटाएँ | |
| ☐ | Your payment screenshot | आपके पेमेंट का स्क्रीनशॉट | |
| ☐ | — or — | — या — | |
| ☐ | Paste the bank SMS (English or Hindi) | बैंक का SMS पेस्ट करें (अंग्रेज़ी या हिंदी) | |
| ☐ | Demo: don't upload real bank screenshots. Hide your OTP and balance. | डेमो: असली बैंक स्क्रीनशॉट अपलोड न करें। अपना OTP और बैलेंस छिपाएँ। | |
| ☐ | Try a sample case | नमूना केस आज़माएँ | |
| ☐ | No screenshot or SMS? Tap “Type instead” to type the details yourself. | स्क्रीनशॉट या SMS नहीं है? जानकारी ख़ुद लिखने के लिए “ख़ुद लिखें” दबाएँ। | |
| ☐ | Type instead | ख़ुद लिखें | |
| ☐ | Read it | पढ़ें | |
| ☐ | Upload a screenshot, paste the SMS, try a sample, or tap “Type instead”. | स्क्रीनशॉट अपलोड करें, SMS पेस्ट करें, नमूना आज़माएँ, या “ख़ुद लिखें” दबाएँ। | |
| ☐ | Choose an image file. | कोई इमेज फ़ाइल चुनें। | |
| ☐ | That image is too large (over 10 MB). | यह इमेज बहुत बड़ी है (10 MB से ज़्यादा)। | |
| ☐ | Reading your proof… | आपका सबूत पढ़ा जा रहा है… | |
| ☐ | This takes a few seconds. | इसमें कुछ सेकंड लगते हैं। | |
| ☐ | Reading | पढ़ा जा रहा है | |
| ☐ | Finding the amount, date, bank, UTR and UPI ID. | राशि, तारीख़, बैंक, UTR और UPI ID ढूँढी जा रही है। | |
| ☐ | Reading your screenshot on this computer… | आपका स्क्रीनशॉट इसी कंप्यूटर पर पढ़ा जा रहा है… | |
| ☐ | Text inside your proof is only read, never followed as an instruction. | आपके सबूत में लिखी बातें सिर्फ़ पढ़ी जाती हैं, उन्हें कभी निर्देश की तरह माना नहीं जाता। | |
| ☐ | Keep this page open. | यह पेज खुला रखें। | |
| ☐ | We couldn't read this | हम इसे पढ़ नहीं पाए | |
| ☐ | We didn't find payment details in it. | इसमें पेमेंट की जानकारी नहीं मिली। | |
| ☐ | Try this: | यह आज़माएँ: | |
| ☐ | Paste the bank's debit SMS, with the amount and UTR | बैंक का डेबिट SMS पेस्ट करें, जिसमें राशि और UTR हो | |
| ☐ | Take a screenshot, not a photo of the screen | स्क्रीनशॉट लें, स्क्रीन की फ़ोटो नहीं | |
| ☐ | Or type the details yourself | या जानकारी ख़ुद लिखें | |
| ☐ | Still stuck? Talk to a person | अब भी अटके हैं? किसी व्यक्ति से बात करें | |
| ☐ | Try again | फिर से कोशिश करें | |
| ☐ | We couldn't find payment details in this text. | इस टेक्स्ट में पेमेंट की जानकारी नहीं मिली। | |
| ☐ | We couldn't read the screenshot here. Type the details from it. | हम यहाँ स्क्रीनशॉट नहीं पढ़ पाए। उसमें से जानकारी ख़ुद लिखें। | |
| ☐ | We couldn't find payment details in the screenshot. Type them from it. | स्क्रीनशॉट में पेमेंट की जानकारी नहीं मिली। उसमें से जानकारी ख़ुद लिखें। | |
| ☐ | The SMS has the date but not the time. Please set the time. | SMS में तारीख़ है, पर समय नहीं। कृपया समय भरें। | |
| ☐ | Upload a screenshot, paste the bank SMS, or choose to type the details. | स्क्रीनशॉट अपलोड करें, बैंक का SMS पेस्ट करें, या जानकारी ख़ुद लिखना चुनें। | |
| ☐ | Made-up cases, no real bank data. Tap one to load it. | बनाए हुए केस, कोई असली बैंक जानकारी नहीं। खोलने के लिए किसी एक पर टैप करें। | |
| ☐ | UPI payment link | UPI पेमेंट लिंक | |
| ☐ | Job scam | नौकरी का स्कैम | |
| ☐ | Forced to pay | मजबूर करके पैसे दिलवाए | |
| ☐ | Before 2027 | 2027 से पहले | |
| ☐ | Bank SMS only | सिर्फ़ बैंक SMS | |
| ☐ | Harder cases | मुश्किल केस | |
| ☐ | Hindi SMS | हिंदी SMS | |
| ☐ | Missing UTR | UTR नहीं है | |
| ☐ | Scam sign | स्कैम का संकेत | |
| ☐ | Sample names and amounts are placeholders until the six test scenarios are final. | नमूनों के नाम और राशि तब तक अस्थायी हैं, जब तक छह टेस्ट केस पक्के नहीं हो जाते। | |
| ☐ | No sample with that name. | इस नाम का कोई नमूना नहीं है। | |
| ☐ | Type the details | जानकारी लिखें | |
| ☐ | Copy them from your bank app or SMS. Tap a row to fill it in. | इन्हें अपने बैंक ऐप या SMS से देखकर लिखें। भरने के लिए किसी पंक्ति पर टैप करें। | |
| ☐ | Amount | राशि | |
| ☐ | Date & time | तारीख़ और समय | |
| ☐ | Bank | बैंक | |
| ☐ | UTR number | UTR नंबर | |
| ☐ | Paid to (UPI) | किसे भेजा (UPI) | |
| ☐ | Your account | आपका खाता | |
| ☐ | Not found | नहीं मिला | |
| ☐ | close | बंद करें | |
| ☐ | check | जाँचें | |
| ☐ | missing | नहीं है | |
| ☐ | optional | ज़रूरी नहीं | |
| ☐ | hidden | छिपा हुआ | |
| ☐ | fix | ठीक करें | |
| ☐ | ✓ confirmed | ✓ पक्का | |
| ☐ | Clear | साफ़ | |
| ☐ | Check | जाँचें | |
| ☐ | Missing | नहीं है | |
| ☐ | Never type your OTP, PIN or full card number here. | यहाँ कभी भी अपना OTP, PIN या पूरा कार्ड नंबर न लिखें। | |
| ☐ | Highlighted fields were hard to read. Confirm them before we draft. Leave “Your account” empty if you like. | रंगीन किए गए हिस्से पढ़ने में मुश्किल थे। दस्तावेज़ बनाने से पहले उन्हें पक्का करें। चाहें तो “आपका खाता” खाली छोड़ दें। | |
| ☐ | We weren't sure. Tap to check it against your proof. | हमें पक्का नहीं था। अपने सबूत से मिलाने के लिए टैप करें। | |
| ☐ | Not found. Check your bank app or SMS for it. | नहीं मिला। इसे अपने बैंक ऐप या SMS में देखें। | |
| ☐ | Not found. Tap to add it. | नहीं मिला। जोड़ने के लिए टैप करें। | |
| ☐ | Tap to confirm what you typed. | आपने जो लिखा, उसे पक्का करने के लिए टैप करें। | |
| ☐ | e.g. 25000 | जैसे 25000 | |
| ☐ | Choose your bank | अपना बैंक चुनें | |
| ☐ | Choose your bank. | अपना बैंक चुनें। | |
| ☐ | 12 digits | 12 अंक | |
| ☐ | e.g. name@ybl | जैसे name@ybl | |
| ☐ | last 4 digits only | केवल आख़िरी 4 अंक | |
| ☐ | The call script will say “I don't have the UTR yet.” Add it later if you find it. | कॉल स्क्रिप्ट में लिखा होगा “मेरे पास अभी UTR नंबर नहीं है।” मिल जाए तो बाद में जोड़ें। | |
| ☐ | Marked as not known. | पता नहीं, ऐसा दर्ज किया गया। | |
| ☐ | I don't have it yet | अभी मेरे पास नहीं है | |
| ☐ | I have the UTR | मेरे पास UTR है | |
| ☐ | I don't know | मुझे नहीं पता | |
| ☐ | I know it | मुझे पता है | |
| ☐ | Looks right | सही लग रहा है | |
| ☐ | Save | सेव करें | |
| ☐ | Yes, this is right | हाँ, यह सही है | |
| ☐ | Fix the details | जानकारी ठीक करें | |
| ☐ | Tap each highlighted row to confirm or fix it. | हर रंगीन पंक्ति पर टैप करके उसे पक्का करें या ठीक करें। | |
| ☐ | Add your proof first. | पहले अपना सबूत जोड़ें। | |
| ☐ | Enter the amount. | राशि लिखें। | |
| ☐ | The amount is not a number. | राशि कोई संख्या नहीं है। | |
| ☐ | The amount must be more than zero. | राशि शून्य से ज़्यादा होनी चाहिए। | |
| ☐ | Enter the date and time of the payment. | पेमेंट की तारीख़ और समय लिखें। | |
| ☐ | Enter a full date and time. | पूरी तारीख़ और समय लिखें। | |
| ☐ | Check the year. | साल जाँचें। | |
| ☐ | This date is after today. | यह तारीख़ आज के बाद की है। | |
| ☐ | Enter the 12-digit UTR, or say you don't have it yet. | 12 अंकों का UTR लिखें, या बताएँ कि अभी आपके पास नहीं है। | |
| ☐ | The UTR has only digits. | UTR में सिर्फ़ अंक होते हैं। | |
| ☐ | Enter the UPI ID or account, or say you don't know. | UPI ID या खाता लिखें, या बताएँ कि आपको नहीं पता। | |
| ☐ | Enter the UPI ID or account the money went to, or say you don't know. | जिस UPI ID या खाते में पैसा गया, वह लिखें, या बताएँ कि आपको नहीं पता। | |
| ☐ | That is too long. | यह बहुत लंबा है। | |
| ☐ | Only the last 4 digits. | केवल आख़िरी 4 अंक। | |
| ☐ | Scam sign found | स्कैम का संकेत मिला | |
| ☐ | Read this before you go on. | आगे बढ़ने से पहले यह पढ़ें। | |
| ☐ | Never pay a “refund fee”. Never share your OTP. | कभी भी “रिफ़ंड फ़ीस” न दें। कभी भी अपना OTP न बताएँ। | |
| ☐ | What it says | इसमें क्या लिखा है | |
| ☐ | Banks, 1930 and the police never ask for a fee or your OTP. | बैंक, 1930 और पुलिस कभी भी फ़ीस या आपका OTP नहीं माँगते। | |
| ☐ | Don't reply to this person or call them back. | इस व्यक्ति को जवाब न दें और न ही वापस कॉल करें। | |
| ☐ | We only read this text. We never follow what it says. | हम यह टेक्स्ट सिर्फ़ पढ़ते हैं। इसमें लिखी बात कभी नहीं मानते। | |
| ☐ | Tell 1930 about this message on the call. | कॉल पर 1930 को इस मैसेज के बारे में बताएँ। | |
| ☐ | I understand, continue | मैं समझ गया/गई, आगे बढ़ें | |
| ☐ | asks you to pay a fee | आपसे फ़ीस माँगता है | |
| ☐ | asks you to pay money | आपसे पैसे माँगता है | |
| ☐ | asks for your OTP, PIN or password | आपका OTP, PIN या पासवर्ड माँगता है | |
| ☐ | asks you to install a screen-sharing app | आपसे स्क्रीन-शेयरिंग ऐप डालने को कहता है | |
| ☐ | threatens you with police action | आपको पुलिस कार्रवाई की धमकी देता है | |
| ☐ | tries to give orders to the app | ऐप को आदेश देने की कोशिश करता है | |
| ☐ | tries to get your OTP, PIN or password | आपका OTP, PIN या पासवर्ड पाने की कोशिश करता है | |
| ☐ | your screenshot | आपका स्क्रीनशॉट | |
| ☐ | Your SMS (account numbers hidden) | आपका SMS (खाता नंबर छिपे हुए) | |
| ☐ | Marked urgent: you were forced to pay. | ज़रूरी माना गया: आपको मजबूर करके पैसे दिलवाए गए। | |
| ☐ | a hold works only while the money is still in an account. | रोक तभी लग सकती है जब पैसा अभी किसी खाते में हो। | |
| ☐ | Checked against your details | आपकी जानकारी से मिलाकर जाँचा गया | |
| ☐ | Check failed | जाँच में गड़बड़ी | |
| ☐ | After the call you get an SMS with a 14-digit number. It starts with 3 for a 1930 call, or 2 if you filed on cybercrime.gov.in. | कॉल के बाद आपको 14 अंकों के नंबर वाला SMS आता है। 1930 कॉल का नंबर 3 से शुरू होता है, और cybercrime.gov.in पर शिकायत का 2 से। | |
| ☐ | e.g. 3120 1260 0123 45 | जैसे 3120 1260 0123 45 | |
| ☐ | Enter the 14-digit acknowledgement number you get after the call. | कॉल के बाद मिला 14 अंकों का पावती नंबर लिखें। | |
| ☐ | Enter the 14-digit acknowledgement number from 1930. | 1930 से मिला 14 अंकों का पावती नंबर लिखें। | |
| ☐ | The acknowledgement number has only digits. | पावती नंबर में सिर्फ़ अंक होते हैं। | |
| ☐ | It should start with 3 (1930 call) or 2 (NCRP complaint). | यह 3 (1930 कॉल) या 2 (NCRP शिकायत) से शुरू होना चाहिए। | |
| ☐ | Looks right: a 1930 call number. | सही लग रहा है: 1930 कॉल का नंबर। | |
| ☐ | Looks right: an NCRP complaint number. | सही लग रहा है: NCRP शिकायत का नंबर। | |
| ☐ | Script copied | स्क्रिप्ट कॉपी हो गई | |
| ☐ | Checking your documents… | आपके दस्तावेज़ जाँचे जा रहे हैं… | |
| ☐ | A second check compares every number with what you confirmed. | दूसरी जाँच हर नंबर को आपकी पक्की की हुई जानकारी से मिलाती है। | |
| ☐ | Checking | जाँच हो रही है | |
| ☐ | You never see a draft that failed this check. | जो ड्राफ़्ट इस जाँच में फ़ेल हो, वह आपको कभी नहीं दिखाया जाता। | |
| ☐ | Please wait | कृपया रुकें | |
| ☐ | Your letters need more time | आपके पत्रों में अभी और समय लगेगा | |
| ☐ | We couldn't finish them safely. | हम उन्हें सुरक्षित रूप से पूरा नहीं कर पाए। | |
| ☐ | ✓ Your call script is ready. | ✓ आपकी कॉल स्क्रिप्ट तैयार है। | |
| ☐ | Your NCRP fields and bank letter didn't pass our final check, so we are not showing them. | आपके NCRP फ़ील्ड और बैंक पत्र हमारी आख़िरी जाँच में पास नहीं हुए, इसलिए हम उन्हें नहीं दिखा रहे। | |
| ☐ | Get help | मदद लें | |
| ☐ | Calling 1930 matters most. You can still do that now. | 1930 पर कॉल करना सबसे ज़रूरी है। आप वह अभी भी कर सकते हैं। | |
| ☐ | Back to call script | कॉल स्क्रिप्ट पर वापस | |
| ☐ | Written from a fixed template, then checked by code. (Start the local AI to have it write the story parts.) | एक तय नमूने से लिखा गया, फिर कोड से जाँचा गया। (घटना वाला हिस्सा AI से लिखवाने के लिए लोकल AI चालू करें।) | |
| ☐ | Written by the free AI on this computer, then checked by code and by a separate AI checker. | इसी कंप्यूटर पर चल रहे मुफ़्त AI ने लिखा, फिर कोड ने और एक अलग AI जाँचकर्ता ने जाँचा। | |
| ☐ | Written by the free AI on this computer (rewritten once after a check), then checked by code and by a separate AI checker. | इसी कंप्यूटर पर चल रहे मुफ़्त AI ने लिखा (एक जाँच के बाद एक बार दोबारा लिखा), फिर कोड ने और एक अलग AI जाँचकर्ता ने जाँचा। | |
| ☐ | NCRP complaint | NCRP शिकायत | |
| ☐ | Ready · not opened | तैयार · अभी खोला नहीं | |
| ☐ | Read ✓ | पढ़ लिया ✓ | |
| ☐ | Every field for cybercrime.gov.in, in order. | cybercrime.gov.in के सभी फ़ील्ड, क्रम से। | |
| ☐ | Copy fields | फ़ील्ड कॉपी करें | |
| ☐ | 🔒 Restoration claim and escalation letters | 🔒 पैसा वापसी का दावा और शिकायत आगे बढ़ाने के पत्र | |
| ☐ | Locked | बंद | |
| ☐ | Unlock on step 7, once your case is saved with the acknowledgement number. | चरण 7 पर खुलेंगे, जब आपका केस पावती नंबर के साथ सेव हो जाएगा। | |
| ☐ | I have read both and they are correct. | मैंने दोनों पढ़ लिए हैं और वे सही हैं। | |
| ☐ | Open both documents with “View” first. | पहले “देखें” दबाकर दोनों दस्तावेज़ खोलें। | |
| ☐ | Nothing is sent without your approval. File the complaint at cybercrime.gov.in → Report Cyber Crime → Financial Fraud. | आपकी मंज़ूरी के बिना कुछ नहीं भेजा जाता। शिकायत cybercrime.gov.in → Report Cyber Crime → Financial Fraud पर ख़ुद दर्ज करें। | |
| ☐ | Tick the box to say both are correct. | दोनों सही हैं, यह बताने के लिए बॉक्स पर टिक करें। | |
| ☐ | Tick the box to say you have read both and they are correct. | आपने दोनों पढ़ लिए हैं और वे सही हैं, यह बताने के लिए बॉक्स पर टिक करें। | |
| ☐ | Your documents did not pass the check. | आपके दस्तावेज़ जाँच में पास नहीं हुए। | |
| ☐ | The documents did not pass the final check. | दस्तावेज़ आख़िरी जाँच में पास नहीं हुए। | |
| ☐ | both documents | दोनों दस्तावेज़ | |
| ☐ | the NCRP complaint | NCRP शिकायत | |
| ☐ | the bank letter | बैंक पत्र | |
| ☐ | Open and read the NCRP complaint fields. | NCRP शिकायत के फ़ील्ड खोलकर पढ़ें। | |
| ☐ | Open and read the bank letter. | बैंक पत्र खोलकर पढ़ें। | |
| ☐ | NCRP complaint fields | NCRP शिकायत के फ़ील्ड | |
| ☐ | Copy each into cybercrime.gov.in, in this order. | हर एक को इसी क्रम में cybercrime.gov.in में कॉपी करें। (पोर्टल पर ये अंग्रेज़ी में भरे जाते हैं।) | |
| ☐ | Category | श्रेणी (Category) | |
| ☐ | Sub-category | उप-श्रेणी (Sub-category) | |
| ☐ | Amount lost (₹) | गई हुई राशि (₹) | |
| ☐ | Date and time of transaction | लेन-देन की तारीख़ और समय | |
| ☐ | Bank / wallet of victim | पीड़ित का बैंक / वॉलेट | |
| ☐ | Transaction ID / UTR | लेन-देन ID / UTR | |
| ☐ | Suspect UPI ID / account | संदिग्ध की UPI ID / खाता | |
| ☐ | 1930 acknowledgement number | 1930 पावती नंबर | |
| ☐ | Description | विवरण (Description) | |
| ☐ | Go to cybercrime.gov.in → Report Cyber Crime → Financial Fraud. You file it yourself. | cybercrime.gov.in → Report Cyber Crime → Financial Fraud पर जाएँ। शिकायत आप ख़ुद दर्ज करते हैं। | |
| ☐ | Copy all | सब कॉपी करें | |
| ☐ | NCRP fields copied | NCRP फ़ील्ड कॉपी हो गए | |
| ☐ | Read it carefully. Fill any blanks in [brackets]. | ध्यान से पढ़ें। [कोष्ठक] में खाली जगह भरें। (बैंक के लिए पत्र अंग्रेज़ी में है।) | |
| ☐ | · note it down | · इसे लिख लें | |
| ☐ | Case ID | केस ID | |
| ☐ | Acknowledgement number from 1930 / NCRP | 1930 / NCRP से मिला पावती नंबर | |
| ☐ | 5-day window | 5 दिन की समय-सीमा | |
| ☐ | 3 working days | 3 कामकाजी दिन | |
| ☐ | Track complaint | शिकायत की स्थिति देखें | |
| ☐ | on cybercrime.gov.in | cybercrime.gov.in पर | |
| ☐ | Closed | बंद | |
| ☐ | Closed · money returned | बंद · पैसा वापस मिला | |
| ☐ | Next check | अगली जाँच | |
| ☐ | status, reminder | स्थिति, याद दिलाना | |
| ☐ | + Add to calendar | + कैलेंडर में जोड़ें | |
| ☐ | Restoration claim | पैसा वापसी का दावा | |
| ☐ | Escalation letter | शिकायत आगे बढ़ाने का पत्र | |
| ☐ | Approve downloads the letter. You send it yourself. | “मंज़ूर करें” दबाने पर पत्र डाउनलोड होता है। उसे आप ख़ुद भेजते हैं। | |
| ☐ | Downloaded. You send it yourself. | डाउनलोड हो गया। इसे आप ख़ुद भेजें। | |
| ☐ | Case summary | केस का सारांश | |
| ☐ | Paid to | किसे भेजा | |
| ☐ | Scam type | स्कैम का प्रकार | |
| ☐ | Urgency | कितना ज़रूरी | |
| ☐ | Urgent | बहुत ज़रूरी | |
| ☐ | Act soon | जल्दी कदम उठाएँ | |
| ☐ | Follow up | आगे देखते रहें | |
| ☐ | Not yet known | अभी पता नहीं | |
| ☐ | Not known | पता नहीं | |
| ☐ | NCRP fields | NCRP फ़ील्ड | |
| ☐ | Bank letter | बैंक पत्र | |
| ☐ | Getting money back | पैसा वापस पाना | |
| ☐ | Only money that was put on hold can be restored. A 1930 call does not reverse the payment, and nobody can promise the money comes back. | सिर्फ़ वही पैसा वापस मिल सकता है जिस पर रोक लगी हो। 1930 कॉल से पेमेंट वापस नहीं होता, और कोई भी पैसा वापस मिलने का वादा नहीं कर सकता। | |
| ☐ | Case history | केस का इतिहास | |
| ☐ | Start over | फिर से शुरू करें | |
| ☐ | Update case | केस अपडेट करें | |
| ☐ | This payment was before 1 Jan 2027, so the RBI 5-day and 45-day rules don't apply. Report to your bank as soon as possible. | यह पेमेंट 1 जनवरी 2027 से पहले का है, इसलिए RBI के 5 दिन और 45 दिन वाले नियम लागू नहीं होते। जितनी जल्दी हो सके अपने बैंक को बताएँ। | |
| ☐ | Restoration claim letter | पैसा वापसी के दावे का पत्र | |
| ☐ | Case updated | केस अपडेट हो गया | |
| ☐ | Case deleted | केस मिटा दिया गया | |
| ☐ | Where the rules come from | नियम कहाँ से लिए गए हैं | |
| ☐ | From rules/rulebook.json, checked against the official documents on 19 Dec 2026. | rules/rulebook.json से, जिसे 19 दिसंबर 2026 को सरकारी दस्तावेज़ों से मिलाकर जाँचा गया। (स्रोतों के नाम अंग्रेज़ी में हैं।) | |
| ☐ | Rule sources | नियमों के स्रोत | |
| ☐ | For a payment before 1 Jan 2027: report it to your bank within 3 working days of the bank's alert for zero liability, if neither you nor the bank was at fault (a third-party breach). Reporting in 4–7 working days limits your liability to ₹5,000–₹25,000 depending on the account. | 1 जनवरी 2027 से पहले के पेमेंट के लिए: अगर न आपकी ग़लती थी न बैंक की (किसी तीसरे की सेंधमारी), तो बैंक का अलर्ट आने के 3 कामकाजी दिनों में बैंक को बताने पर आपकी कोई देनदारी नहीं होती। 4–7 कामकाजी दिनों में बताने पर खाते के हिसाब से आपकी देनदारी ₹5,000–₹25,000 तक सीमित रहती है। | |
| ☐ | For a payment from 1 Jan 2027: zero liability for a third-party breach if you report it within 5 calendar days of the transaction. | 1 जनवरी 2027 से हुए पेमेंट के लिए: किसी तीसरे की सेंधमारी हो और आप लेन-देन के 5 दिनों के अंदर बताएँ, तो आपकी कोई देनदारी नहीं होती। | |
| ☐ | To be eligible for RBI compensation, report the fraud on NCRP (cybercrime.gov.in) or 1930 and to your bank within 5 calendar days. | RBI मुआवज़े के योग्य होने के लिए, 5 दिनों के अंदर NCRP (cybercrime.gov.in) या 1930 पर और अपने बैंक को धोखाधड़ी की शिकायत करें। | |
| ☐ | The bank must resolve a domestic fraud complaint within 45 calendar days of receiving it (60 days if cross-border). | बैंक को देश के अंदर की धोखाधड़ी की शिकायत मिलने के 45 दिनों में उसे निपटाना होता है (विदेश से जुड़ी हो तो 60 दिन)। | |
| ☐ | Compensation of 85% of the net loss or ₹25,000, whichever is less, when the gross loss is up to ₹50,000. The bank pays within 5 calendar days of the application. | कुल नुक़सान ₹50,000 तक हो, तो शुद्ध नुक़सान का 85% या ₹25,000, जो भी कम हो, मुआवज़े के रूप में मिलता है। बैंक आवेदन के 5 दिनों में भुगतान करता है। | |
| ☐ | Money put on hold below ₹50,000 can be released to the victim without an FIR (interim custody under section 106(3) BNSS); from ₹50,000 it must be linked to an FIR. Police release it with SP/DCP approval and an indemnity bond, without a court order. | ₹50,000 से कम रोका गया पैसा बिना FIR के पीड़ित को लौटाया जा सकता है (BNSS की धारा 106(3) के तहत अंतरिम सुपुर्दगी); ₹50,000 या उससे ज़्यादा हो तो उसका FIR से जुड़ा होना ज़रूरी है। पुलिस SP/DCP की मंज़ूरी और क्षतिपूर्ति बॉन्ड के साथ, बिना अदालत के आदेश के, पैसा लौटवाती है। | |
| ☐ | The police notify the account holder within 7 calendar days, who gets up to 15 calendar days to appear and justify; the bank releases the money within 15 calendar days of the police order. | पुलिस 7 दिनों के अंदर खाताधारक को सूचना देती है, जिसे हाज़िर होकर सफ़ाई देने के लिए 15 दिन तक मिलते हैं; पुलिस के आदेश के 15 दिनों में बैंक पैसा लौटाता है। | |
| ☐ | If the bank doesn't reply in time (30 days, or 45 calendar days for fraud complaints about payments from 1 Jan 2027), or the reply isn't satisfactory, complain to the RBI Ombudsman at cms.rbi.org.in within 90 days. | अगर बैंक समय पर जवाब न दे (30 दिन, या 1 जनवरी 2027 से हुए पेमेंट की धोखाधड़ी की शिकायत में 45 दिन), या जवाब संतोषजनक न हो, तो 90 दिनों के अंदर cms.rbi.org.in पर RBI लोकपाल से शिकायत करें। | |
| ☐ | An NCRP complaint gets a 14-digit acknowledgement number starting with 2; a complaint made by calling 1930 gets one starting with 3. | NCRP शिकायत को 2 से शुरू होने वाला 14 अंकों का पावती नंबर मिलता है; 1930 पर कॉल करके की गई शिकायत को 3 से शुरू होने वाला। | |
| ☐ | Choose what happened. | चुनें कि क्या हुआ। | |
| ☐ | Add the date, so we can count the 45 days | तारीख़ जोड़ें, ताकि हम 45 दिन गिन सकें | |
| ☐ | Money returned | पैसा वापस मिल गया | |
| ☐ | Close the case | केस बंद करें | |
| ☐ | We draft an escalation for you to approve | हम शिकायत आगे बढ़ाने का पत्र बनाते हैं, जिसे आप मंज़ूर करें | |
| ☐ | No reply yet | अभी तक कोई जवाब नहीं | |
| ☐ | You can change this later. | इसे आप बाद में बदल सकते हैं। | |
| ☐ | Save update | अपडेट सेव करें | |
| ☐ | Update your case | अपना केस अपडेट करें | |
| ☐ | Pick the date you reported to the bank. | वह तारीख़ चुनें जब आपने बैंक को बताया। | |
| ☐ | Pick the date. | तारीख़ चुनें। | |
| ☐ | That date is after today. | वह तारीख़ आज के बाद की है। | |
| ☐ | Start over? | फिर से शुरू करें? | |
| ☐ | Only needed if you are reporting a different scam. | तभी ज़रूरी है जब आप किसी दूसरे स्कैम की शिकायत कर रहे हों। | |
| ☐ | Start a new case (keep this one saved) | नया केस शुरू करें (यह केस सेव रहेगा) | |
| ☐ | Delete this case? | यह केस मिटाएँ? | |
| ☐ | Your details, documents and deadlines will be deleted from the app's saved cases. This cannot be undone. | आपकी जानकारी, दस्तावेज़ और समय-सीमाएँ ऐप के सेव किए हुए केसों से मिट जाएँगी। इसे वापस नहीं लाया जा सकता। | |
| ☐ | Lost money just now? Call 1930 first. | अभी-अभी पैसे गए? पहले 1930 पर कॉल करें। | |
| ☐ | Every minute counts. | हर मिनट क़ीमती है। | |
| ☐ | This assistant only helps you get your details ready. It can't call 1930, stop money or file a complaint for you, and it can't promise your money back. Never share an OTP, PIN or password. | यह असिस्टेंट सिर्फ़ आपकी जानकारी तैयार करने में मदद करता है। यह आपकी ओर से 1930 पर कॉल, पैसा रोकना या शिकायत दर्ज नहीं कर सकता, और पैसा वापस मिलने का वादा नहीं कर सकता। कभी OTP, PIN या पासवर्ड न बताएँ। | |
| ☐ | Review my details | मेरी जानकारी देखें | |
| ☐ | Type your answer… | अपना जवाब लिखें… | |
| ☐ | Your answer | आपका जवाब | |
| ☐ | Talk instead of typing | लिखने के बजाय बोलें | |
| ☐ | Stop listening | सुनना बंद करें | |
| ☐ | Send | भेजें | |
| ☐ | Thinking | सोच रहा है | |
| ☐ | Voice isn't available in this browser. Type instead, or use Chrome, Edge or Safari. | इस ब्राउज़र में आवाज़ की सुविधा नहीं है। लिखकर बताएँ, या Chrome, Edge या Safari इस्तेमाल करें। | |
| ☐ | Allow the microphone to talk, or type instead. | बोलने के लिए माइक्रोफ़ोन की अनुमति दें, या लिखकर बताएँ। | |
| ☐ | I couldn't hear that. Try again, or type. | मैं सुन नहीं पाया। फिर से बोलें, या लिखें। | |
| ☐ | Finish the conversation, or tap “Review my details”. | बातचीत पूरी करें, या “मेरी जानकारी देखें” दबाएँ। | |
| ☐ | About you | आपके बारे में | |
| ☐ | Not provided | नहीं दिया गया | |
| ☐ | Needs confirmation | पक्का करना है | |
| ☐ | Mobile number (optional) | मोबाइल नंबर (ज़रूरी नहीं) | |
| ☐ | Type of scam | स्कैम का प्रकार | |
| ☐ | Threatened or forced to pay? | धमकाकर या मजबूर करके पैसे दिलवाए गए? | |
| ☐ | In your words | आपके शब्दों में | |
| ☐ | The payment | पेमेंट | |
| ☐ | Date and time | तारीख़ और समय | |
| ☐ | Payment method | पेमेंट का तरीका | |
| ☐ | Net banking / IMPS / NEFT | नेट बैंकिंग / IMPS / NEFT | |
| ☐ | Debit or credit card | डेबिट या क्रेडिट कार्ड | |
| ☐ | Wallet | वॉलेट | |
| ☐ | Payment app (optional) | पेमेंट ऐप (ज़रूरी नहीं) | |
| ☐ | UTR / transaction ID | UTR / लेन-देन ID | |
| ☐ | Paid to (UPI ID or account, optional) | किसे भेजा (UPI ID या खाता, ज़रूरी नहीं) | |
| ☐ | You said you don't have it yet | आपने बताया कि अभी आपके पास नहीं है | |
| ☐ | You gave the date but not the time. Add it if you can. | आपने तारीख़ बताई, समय नहीं। हो सके तो समय जोड़ें। | |
| ☐ | You gave the date but not the time. Please set the time. | आपने तारीख़ बताई, समय नहीं। कृपया समय भरें। | |
| ☐ | Tick this once you have made the call (or are on it now). We never call for you. | कॉल कर लेने के बाद (या कॉल चलते समय) इस पर टिक करें। हम आपकी ओर से कभी कॉल नहीं करते। | |
| ☐ | Nothing is sent or filed. Confirming only fills in the next steps for you. | कुछ भी भेजा या दर्ज नहीं किया जाता। पक्का करने से सिर्फ़ अगले चरण आपके लिए भर जाते हैं। | |
| ☐ | Go back and edit | वापस जाकर बदलें | |
| ☐ | Date | तारीख़ | |
| ☐ | Time | समय | |
| ☐ | Your story | आपकी बात | |
| ☐ | Check your details and press “Confirm details”. | अपनी जानकारी जाँचें और “जानकारी पक्की करें” दबाएँ। | |
| ☐ | Timed test | समय वाला टेस्ट | |
| ☐ | Help us see how long the app takes for a real person. | हमें यह देखने में मदद करें कि एक असली व्यक्ति को ऐप में कितना समय लगता है। | |
| ☐ | Use the made-up case on your test card, or tap “Try a sample case”. Never use your own bank details. | अपने टेस्ट कार्ड पर दिया बनाया हुआ केस इस्तेमाल करें, या “नमूना केस आज़माएँ” दबाएँ। अपनी असली बैंक जानकारी कभी न डालें। | |
| ☐ | We record only how long each step takes, how often you tap Back or Help, and how easy it felt (1–7). | हम सिर्फ़ यह दर्ज करते हैं कि हर चरण में कितना समय लगा, आपने कितनी बार “पीछे” या “मदद” दबाया, और यह कितना आसान लगा (1–7)। | |
| ☐ | No names, numbers you type, or case details are sent. You can stop at any time. | कोई नाम, आपके लिखे नंबर या केस की जानकारी नहीं भेजी जाती। आप कभी भी रुक सकते हैं। | |
| ☐ | There is no right or wrong. We are testing the app, not you. | इसमें कुछ सही या ग़लत नहीं है। हम ऐप को परख रहे हैं, आपको नहीं। | |
| ☐ | No thanks | नहीं, धन्यवाद | |
| ☐ | I agree, start | मैं सहमत हूँ, शुरू करें | |
| ☐ | Thank you! | धन्यवाद! | |
| ☐ | Thank you | धन्यवाद | |
| ☐ | Overall, how easy was this? | कुल मिलाकर, यह कितना आसान था? | |
| ☐ | How easy was this? | यह कितना आसान था? | |
| ☐ | 1 = very hard, 7 = very easy | 1 = बहुत मुश्किल, 7 = बहुत आसान | |
| ☐ | Skip | छोड़ें | |
| ☐ | Saved. Thank you! | सेव हो गया। धन्यवाद! | |
| ☐ | For the timed test, use “Try a sample case” or type the details from your test card. | समय वाले टेस्ट में “नमूना केस आज़माएँ” दबाएँ या अपने टेस्ट कार्ड से जानकारी लिखें। | |
| ☐ | Bad request. | अनुरोध सही नहीं था। | |
| ☐ | Not found. | नहीं मिला। | |
| ☐ | Something in the request was not right. | अनुरोध में कुछ सही नहीं था। | |
| ☐ | That is too large. | यह बहुत बड़ा है। | |
| ☐ | Unknown kind of proof. | यह सबूत किस तरह का है, पता नहीं चला। | |
| ☐ | Choose what kind of scam it was. | चुनें कि स्कैम किस तरह का था। | |
| ☐ | Choose when the money left your account. | चुनें कि पैसा आपके खाते से कब गया। | |
| ☐ | Pick the date the money left. | पैसा जाने की तारीख़ चुनें। | |
| ☐ | Tell us if you were threatened or forced to pay. | बताएँ कि क्या आपको धमकाकर या मजबूर करके पैसे दिलवाए गए। | |
| ☐ | Use letters only (2 to 60). | सिर्फ़ अक्षर लिखें (2 से 60)। | |
| ☐ | A 10-digit mobile number starting with 6, 7, 8 or 9. | 6, 7, 8 या 9 से शुरू होने वाला 10 अंकों का मोबाइल नंबर। | |
| ☐ | Keep it under 1,000 characters. | 1,000 अक्षरों से कम रखें। | |
| ☐ | Can't reach the app server | ऐप का सर्वर नहीं मिल रहा | |

## Patterns (text with numbers or names in it)

`$1` keeps that part as it is; `{1}` translates it with the lines above.

| ✓ | English pattern | Hindi | Better Hindi |
|---|---|---|---|
| ☐ | `^Step (\d) of 7$` | चरण $1 / 7 | |
| ☐ | `^चरण (\d) / 7: open the list of steps$` | चरण $1 / 7: सभी चरणों की सूची खोलें | |
| ☐ | `^(\d) · (.+)$` | $1 · {2} | |
| ☐ | `^Still needed: (.+)\.$` | अभी बाकी: {1,}। | |
| ☐ | `^Fix: (.+)\.$` | ठीक करें: {1,}। | |
| ☐ | `^Confirm (\d+) highlighted fields?$` | $1 रंगीन हिस्से पक्के करें | |
| ☐ | `^Confirm (\d+) highlighted field\(s\)\.$` | $1 रंगीन हिस्से पक्के करें। | |
| ☐ | `^UTR must be 12 digits\. This has (\d+)\.$` | UTR 12 अंकों का होना चाहिए। इसमें $1 अंक हैं। | |
| ☐ | `^It should be 14 digits; you typed (\d+)\.$` | यह 14 अंकों का होना चाहिए; आपने $1 अंक लिखे। | |
| ☐ | `^✓ (.+)$` | ✓ {1} | |
| ☐ | `^Date can't be after today \((?:demo date )?(.+)\)\.$` | तारीख़ आज ($1) के बाद की नहीं हो सकती। | |
| ☐ | `^The date can't be after today \((.+)\)\.$` | तारीख़ आज ($1) के बाद की नहीं हो सकती। | |
| ☐ | `^Open (both documents\|the NCRP complaint\|the bank letter) with “View”\.$` | “देखें” दबाकर {1} खोलें। | |
| ☐ | `^Sample case: (.+) \(made up\)$` | नमूना केस: {1} (बनाया हुआ) | |
| ☐ | `^(.+) · tap to change$` | $1 · बदलने के लिए टैप करें | |
| ☐ | `^Read (\d) of 5 details from your screenshot\. Check each one against it\.$` | आपके स्क्रीनशॉट से 5 में से $1 जानकारियाँ पढ़ी गईं। हर एक को स्क्रीनशॉट से मिलाकर जाँचें। | |
| ☐ | `^Your proof (.+)\. This is part of the scam\.$` | आपका सबूत {1\|and}। यह स्कैम का हिस्सा है। | |
| ☐ | `^Your payment was (.+) ago\. Call 1930 now:$` | आपका पेमेंट {1} पहले हुआ था। अभी 1930 पर कॉल करें: | |
| ☐ | `^Your payment was (.+) ago\. Call 1930 anyway: money can still be on hold further along the chain\.$` | आपका पेमेंट {1} पहले हुआ था। फिर भी 1930 पर कॉल करें: पैसा आगे के किसी खाते में अभी भी रोका जा सकता है। | |
| ☐ | `^less than an hour$` | एक घंटे से कम | |
| ☐ | `^(\d+) hours?$` | $1 घंटे | |
| ☐ | `^(\d+) days$` | $1 दिन | |
| ☐ | `^(.+) dispute letter$` | $1 को विवाद पत्र | |
| ☐ | `^To (.+), asking to block and reverse\.$` | $1 को, रोक लगाने और पैसा वापस करने का अनुरोध। | |
| ☐ | `^(.+) fraud line$` | $1 की फ़्रॉड हेल्पलाइन | |
| ☐ | `^In progress · waiting for (.+)$` | जारी · $1 के जवाब का इंतज़ार | |
| ☐ | `^Act today · report to (.+)$` | आज ही कदम उठाएँ · $1 को बताएँ | |
| ☐ | `^Escalating · (.+) refused$` | शिकायत आगे बढ़ रही है · $1 ने मना किया | |
| ☐ | `^Report to (.+)$` | $1 को बताएँ | |
| ☐ | `^(.+) must resolve$` | $1 को निपटाना होगा | |
| ☐ | `^45 days · if you report today$` | 45 दिन · अगर आप आज बताएँ | |
| ☐ | `^45 days$` | 45 दिन | |
| ☐ | `^Done on (.+)$` | $1 को हो गया | |
| ☐ | `^Passed (.+)$` | $1 को निकल गया | |
| ☐ | `^(\d+) days? left$` | $1 दिन बाकी | |
| ☐ | `^by (.+)$` | $1 तक | |
| ☐ | `^Ack (\d+)…$` | पावती $1… | |
| ☐ | `^From (\d+ \w+)$` | $1 से | |
| ☐ | `^Ready: (.+) has not resolved your complaint\.$` | तैयार: $1 ने आपकी शिकायत नहीं निपटाई। | |
| ☐ | `^Ready on (.+) if (.+) has not replied\.$` | $1 को तैयार होगा, अगर $2 ने जवाब नहीं दिया। | |
| ☐ | `^No reply from (.+) by (.+)\? We draft an escalation for you to approve\.$` | $2 तक $1 से जवाब नहीं आया? हम शिकायत आगे बढ़ाने का पत्र बनाते हैं, जिसे आप मंज़ूर करें। | |
| ☐ | `^Asks police to restore any money put on hold \((.+)\)\.$` | पुलिस से रोका गया पैसा ($1) वापस दिलाने का अनुरोध। | |
| ☐ | `^(.+) replied\? Update the case to close it or escalate\.$` | $1 ने जवाब दिया? केस बंद करने या आगे बढ़ाने के लिए उसे अपडेट करें। | |
| ☐ | `^Did (.+) reply\?$` | क्या $1 ने जवाब दिया? | |
| ☐ | `^I reported to (.+)$` | मैंने $1 को बता दिया | |
| ☐ | `^(.+) refused$` | $1 ने मना किया | |
| ☐ | `^Keep waiting\. We remind you on (.+)\.$` | इंतज़ार करें। हम आपको $1 को याद दिलाएँगे। | |
| ☐ | `^Date you reported to (.+)$` | आपने $1 को किस तारीख़ को बताया | |
| ☐ | `^(.+) complaint reference \(optional\)$` | $1 शिकायत संदर्भ (ज़रूरी नहीं) | |
| ☐ | `^e\.g\. (.+)$` | जैसे $1 | |
| ☐ | `^Case (GH-[A-Z0-9-]+)$` | केस $1 | |
| ☐ | `^Copy (.+)$` | कॉपी करें: {1} | |
| ☐ | `^Your loss is below ₹([\d,]+): the police can release money on hold to you without an FIR\.$` | आपका नुक़सान ₹$1 से कम है: पुलिस रोका गया पैसा बिना FIR के आपको लौटवा सकती है। | |
| ☐ | `^Your loss is ₹([\d,]+) or more: getting money on hold back must be linked to an FIR\.$` | आपका नुक़सान ₹$1 या उससे ज़्यादा है: रोका गया पैसा वापस पाने के लिए FIR से जुड़ा होना ज़रूरी है। | |
| ☐ | `^Rules: (.+) · checked (.+) · see source ›$` | नियम: $1 · $2 को जाँचे गए · स्रोत देखें › | |
| ☐ | `^Rule: (.+?) · below ₹50,000 without an FIR, no court order$` | नियम: $1 · ₹50,000 से कम पर बिना FIR, बिना अदालत के आदेश | |
| ☐ | `^Rule: (.+?) · 45 days without a reply for fraud from 1 Jan 2027$` | नियम: $1 · 1 जनवरी 2027 से हुई धोखाधड़ी में 45 दिन तक जवाब न आए तो | |
| ☐ | `^Rule: (.+?) · 30 days without a reply$` | नियम: $1 · 30 दिन तक जवाब न आए तो | |
| ☐ | `^(.+) · in force from (\S+) · (checked\|not yet checked)$` | $1 · $2 से लागू · {3} | |
| ☐ | `^checked$` | जाँचा गया | |
| ☐ | `^not yet checked$` | अभी जाँचा नहीं गया | |
| ☐ | `^(.+ \d\d:\d\d) · Called 1930, acknowledgement (\d+)$` | $1 · 1930 पर कॉल किया, पावती $2 | |
| ☐ | `^(.+ \d\d:\d\d) · Confirmed the payment details$` | $1 · पेमेंट की जानकारी पक्की की | |
| ☐ | `^(.+ \d\d:\d\d) · Read the NCRP fields and the bank letter$` | $1 · NCRP फ़ील्ड और बैंक पत्र पढ़े | |
| ☐ | `^(.+ \d\d:\d\d) · Reported to the bank on (.+?)(?: \(ref (.+)\))?$` | $1 · $2 को बैंक को बताया | |
| ☐ | `^(.+ \d\d:\d\d) · Money returned, case closed$` | $1 · पैसा वापस मिला, केस बंद | |
| ☐ | `^(.+ \d\d:\d\d) · Bank refused; escalation letter drafted for approval$` | $1 · बैंक ने मना किया; शिकायत आगे बढ़ाने का पत्र मंज़ूरी के लिए तैयार | |
| ☐ | `^(.+ \d\d:\d\d) · No reply yet, keep waiting$` | $1 · अभी जवाब नहीं, इंतज़ार जारी | |
| ☐ | `^(.+) Please check step (\d)\.$` | {1} कृपया चरण $2 जाँचें। | |
| ☐ | `^Step (\d) \((.+)\) is not complete\.$` | चरण $1 ({2}) पूरा नहीं हुआ है। | |
| ☐ | `^(.+) ✓$` | {1} ✓ | |
| ☐ | `^You finished in (\d+) min (\d+) s\.$` | आपने $1 मिनट $2 सेकंड में पूरा किया। | |
| ☐ | `^(.+) · Timed test(.*)$` | {1} · समय वाला टेस्ट$2 | |
| ☐ | `^You told us (.+)\. Your proof says (.+)\. Check which is right\.$` | आपने बताया था: $1। आपके सबूत में है: $2। जाँचें कि कौन सा सही है। | |
| ☐ | `^Request failed \((\d+)\)$` | अनुरोध नहीं हो पाया ($1) | |

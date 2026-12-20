# 018. Talk bot: Lekha's voice, short questions with buttons, and a pause to correct

Date: 20 Dec 2026 · Status: accepted (issue #60)

## Context
Issue #60 asked for the Lekha female voice, better understanding of speech, predetermined questions that are
direct and simple in both languages, and a pause after each answer so the person can correct a detail before
the next question. Lekha also spoke about herself in the masculine in Hindi ("मैं सुन रहा हूँ").

## Decision
- **Voice:** Apple's Lekha is the first choice in English and Hindi whenever it is installed (the Voice menu still
  lets a person pick another). Everything the assistant says about itself in Hindi is feminine ("मैं सुन रही हूँ",
  "समझ गई", "करूँगी"), and so is every Hindi sentence that has "the assistant" as its subject.
- **Understanding speech:** each answer is made readable before it is read (`intake.hear`): Hindi digits, numbers
  read digit by digit or as "double seven", letters said one by one ("H D F C", "O T P"), commonly misheard names
  ("phone pay", "you pee eye") and times in words ("two pm", "दो बजे"). For the UTR, payee and amount questions
  the microphone keeps listening until about two seconds of silence, so a long number can be read slowly.
- **Questions:** one short, direct question per detail, in a fixed order, in English and Hindi, with a simpler
  second wording. Tap-to-answer buttons under each question (`CHOICES`) are read by the same rules as typed
  answers; a "Question n of N" counter shows progress.
- **Pause to correct:** the reply is split into the read-back ("Got it: ₹30,000.") and the rest. In Talk mode the
  app says the read-back, listens for about three seconds, then asks the next question. "No, it's 40,000"
  changes the value just noted; a plain "no" asks for the right value; "yes" or silence carries on. Typed
  corrections ("no, it was 35000") work too. A plain "no" to the UTR or payee question still means "I don't have it".

## Consequences
- The conversation is shorter and more exact; buttons remove most speech errors for fixed choices.
- Each answer in Talk mode takes about three seconds longer, in exchange for a chance to fix it at once.
- Lekha must be installed on the device (it is on Macs); elsewhere the best other voice is used.

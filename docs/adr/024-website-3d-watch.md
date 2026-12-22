# 024: The website is the inside of a watch

**Decision.** One Three.js scene, a mechanical watch movement, sits behind every page of the website. The first hour on its dial is lit,
a rupee coin rolls through it and a lever stops it. Each page is another place in the same watch, and the eight steps of
"How it works" are eight meshing wheels. GSAP ScrollTrigger moves the camera as the page scrolls.

**Why.** The product is about one hour and many parts passing a case on in order; a watch shows both without decoration for its own sake.

**Rules kept**
- The scene never takes a click or a touch, and nothing needs it: without WebGL a still picture is shown, and with "reduce motion" on nothing moves.
- It loads after the page is ready, stops drawing when it is off screen or the assistant is open, and draws fewer pixels if a device is slow. Phones get a lighter scene.
- No model or texture files: everything is built in code, about 156 KB compressed.
- All words, links and features are the ones the site had before. The assistant itself (`web/`) is unchanged.

**Colours and type** (chosen by the team from six options). Navy with turquoise wheels and accents. Ruby is kept for "Call 1930" and the watch's jewels,
teal still means done or waiting for the person, amber still means "please check". Fraunces for headings, Inter for reading, Mukta for Hindi.
The assistant's gold "act now" panels became turquoise with a ruby button, to match.

**Licences.** Three.js (MIT), Fraunces, Inter, Mukta, Caveat and JetBrains Mono fonts (OFL), GSAP (free for commercial use under its "no charge" licence, but not an open-source licence).

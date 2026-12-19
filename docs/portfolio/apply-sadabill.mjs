#!/usr/bin/env node
// Adds SadaBill to the portfolio. Run from the portfolio folder (the one with package.json):
//   node /path/to/apply-sadabill.mjs
// It edits 6 files and copies 5 images. It stops without writing anything if a file has changed
// in a way it does not expect.
import { readFileSync, writeFileSync, copyFileSync, mkdirSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const files = ["src/portfolioContent.js", "src/caseStudies.js", "src/ProductMark.jsx", "src/styles.css", "tests/content.test.mjs", "AGENTS.md"];
const S = Object.fromEntries(files.map((f) => [f, readFileSync(f, "utf8")]));
const result = (() => {

const must = (cond, msg) => { if (!cond) throw new Error("patch failed: " + msg); };
const rep = (file, find, replace) => { must(S[file].split(find).length === 2, file + " :: " + find.slice(0, 60)); S[file] = S[file].replace(find, () => replace); };
const indent = (text, pad) => text.split("\n").map((l) => (l ? pad + l : l)).join("\n");

// ---------- portfolioContent.js ----------
const card = `{
  slug: "sadabill",
  name: "SadaBill",
  category: "Electricity bill decoder for Pakistan",
  status: "Live · challenge entry",
  image: "/assets/sadabill-results.jpg",
  cover: { src: "/assets/sadabill-results.jpg", alt: "SadaBill on a phone: the amount due, units used against the home's own average, and where the money goes" },
  imageAlt: "SadaBill results screen on a phone",
  images: [
    { src: "/assets/sadabill-results.jpg", alt: "SadaBill results: amount due, due date, units used and where the money goes", crop: "overview" },
    { src: "/assets/sadabill-explain.jpg", alt: "SadaBill charge list with an Urdu explanation and a listen button", crop: "detail" },
  ],
  problem: "A Pakistani electricity bill packs charges, adjustments, taxes and credits onto one crowded page, so people pay it without knowing why it is that amount.",
  intervention: "Wrote the brief and a 15-hour weekend plan, set the rule that the model reads and Python does every sum, then ran a critique, a redesign and an Urdu voice round after submission.",
  outcome: "Live at sadabill.vercel.app and open to everyone. Read 90 of 90 fields correctly on the five hand-labelled training bills, with 166 automated tests.",
  workflow: "Claude reads the photo, Python checks and computes, Claude words the answer from those facts. Built with Claude Code against my brief.",
  tools: ["Claude Code", "Claude API", "Python", "Streamlit", "ElevenLabs"],
  supporting: "Brief · Sprint plan · Accuracy eval · Redesign · Accessibility · Urdu voice",
},
`;
{
  const f = "src/portfolioContent.js";
  const lines = S[f].split("\n");
  const i = lines.findIndex((l) => l.includes('slug: "ba-discovery",'));
  must(i > 0 && lines[i - 1].trim() === "{", "card anchor");
  lines.splice(i - 1, 0, ...indent(card, "    ").replace(/\n$/, "").split("\n"));
  S[f] = lines.join("\n");
  rep(f, '{ value: "5", label: "AI-built products taken from problem to working software, plus a 12-agent discovery pipeline" }', '{ value: "6", label: "AI-built products taken from problem to working software, plus a 12-agent discovery pipeline" }');
  rep(f, '{ value: "4 live", label: "Pennyd, with a paid plan on sale, plus Visu, Needle and Sensecheck" }', '{ value: "5 live", label: "Pennyd, with a paid plan on sale, plus Visu, Needle, Sensecheck and SadaBill" }');
  rep(f, "content.aiProjects.length === 6", "content.aiProjects.length === 7");
}

// ---------- caseStudies.js ----------
const study = `{
  slug: "sadabill",
  name: "SadaBill",
  category: "Electricity bill decoder for Pakistan",
  status: "Live · challenge entry, pre-validation",
  oneLiner: "Take a photo of a K-Electric, LESCO or IESCO bill and get three answers in plain English or Urdu: how much to pay, by when, and why it is that amount.",
  snapshot: [
    { label: "My role", value: "Product owner and sole builder. I wrote the brief and the sprint plan, set the rules, made every product call and directed Claude Code." },
    { label: "Timeline", value: "4 to 6 December 2026 for the challenge, in about 15 focused hours. A redesign and Urdu voice followed on 18 and 19 December." },
    { label: "Stage", value: "Live at sadabill.vercel.app, open to everyone with per-visit limits. Entered in the 10Pearls App Challenge 001, Utility Bill Decoder." },
    { label: "Audience", value: "Households paying K-Electric, LESCO and IESCO bills, on a phone first. Overseas Pakistanis paying a family's bill are a candidate second audience." },
  ],
  links: [{ label: "Visit sadabill.vercel.app", href: "https://sadabill.vercel.app" }],
  images: [
    { src: "/assets/sadabill-start.jpg", alt: "SadaBill start screen: Your bill, in plain words, with a button to snap or upload a bill", caption: "One photo, three answers" },
    { src: "/assets/sadabill-results.jpg", alt: "SadaBill results: amount due, due date, late amount, units used against the home's average, and where the money goes", caption: "The answer first: what to pay, by when, and why" },
    { src: "/assets/sadabill-explain.jpg", alt: "SadaBill charge list with fixed charges explained in Urdu and a listen button", caption: "Tap any line for a plain explanation, in English or Urdu" },
    { src: "/assets/sadabill-urdu-story.jpg", alt: "SadaBill showing the whole bill as a short story in large Urdu text", caption: "The whole bill as a short Urdu story, read aloud" },
  ],
  imageShape: "phone",
  problem: {
    user: "A household in Pakistan holding an electricity bill, usually reading it on a phone, often more at home in Urdu than in English.",
    pain: "One crowded page mixes energy and fixed charges, fuel and quarterly adjustments, several taxes, credits and a late-payment amount. It is hard to tell what is due, by when, and why it changed since last month.",
    insight: "Answer the three questions people actually ask first, explain every line in plain words in both languages, and never let a model do the arithmetic.",
  },
  pmWork: [
    { title: "A brief and a weekend plan", body: "A product brief, then a sprint plan sized to about 15 focused hours in five blocks: 12 hours of must-have scope, and the last block protected for submission." },
    { title: "Rules before code", body: "The model copies values exactly as printed. Python converts amounts, credits and dates, and does every sum. If a bill does not add up it gets one re-read, then a visible flag. Values are never changed to make the maths work." },
    { title: "Accuracy measured, not assumed", body: "Five training bills labelled by hand and an evaluation script that scores every field. The live run read 90 of 90 fields correctly, and both sample answers in the brief matched." },
    { title: "Critique, then a redesign", body: "A critique found the answer started a screen and a half down, took two taps, and showed the bill total as the big number, even on a bill with nothing to pay. I compared three directions and chose answer-first with a chat for questions." },
    { title: "Accessibility as a requirement", body: "A WCAG 2.2 AA target, phone first: 48px buttons, a text alternative for every chart, Urdu marked right to left. An axe-core audit reports no issues at phone and desktop sizes, and the gaps that remain are written down." },
    { title: "Urdu voice, evaluated before built", body: "A ranked study of voice features and of looking bills up online. Lookup was set aside: the utility portals use a captcha and block automated access. The voice features shipped with an ElevenLabs Urdu voice." },
  ],
  decisions: [
    { decision: "The model reads, Python computes", because: "A model that adds up a bill can be confidently wrong. Copying values as printed and doing the maths in tested code makes every number checkable.", cost: "More code to build and test: a normaliser, a facts engine and a calculator tool the model can call." },
    { decision: "Flag, never fix", because: "A bill that fails the checks is shown with a number to check, not silently corrected.", cost: "Some bills show a warning instead of a clean answer." },
    { decision: "No field for personal data", because: "The extraction schema has no place for names, addresses or ID numbers, so the model has nowhere to put them. Answers are scrubbed again.", cost: "SadaBill cannot confirm whose bill it is reading." },
    { decision: "Urdu figures written by code, not a model", because: "Thousands, lakh and crore are easy to get wrong in Urdu. Reviewed fixed text plus Python wording means no model writes an Urdu number.", cost: "Less flexible wording. A new kind of line needs new reviewed text." },
    { decision: "Open to everyone, with limits", because: "A passcode gate kept visitors out. I removed it and kept per-visit caps of 6 bill reads and 20 questions to bound API spend.", cost: "No accounts, so the caps are the only guard against heavy use." },
    { decision: "Not a business, for now", because: "I chose to keep SadaBill a personal end-to-end project rather than add paid plans.", cost: "No revenue test, so willingness to pay is unknown." },
  ],
  shipped: {
    built: [
      "Bill reading for K-Electric, LESCO and IESCO from a photo or scan, with arithmetic checks and one automatic re-read",
      "Answer-first results: amount to pay, due date, late amount, units against the home's own 12-month average, and where the money goes",
      "Tap any charge or tax for a plain explanation in English or Urdu, with a listen button",
      "Questions by text or by voice, answered in the language asked: English, Urdu or Roman Urdu",
      "The whole bill as a 30-second Urdu story read aloud, with an ElevenLabs voice and large Urdu text as the fallback",
      "Two bills compared side by side, and a batch mode that writes the challenge CSV files",
    ],
    notYet: [
      "No analytics, so there are no usage numbers to show",
      "Looking a bill up online by reference number is researched, not built",
      "Not yet tested by hand with TalkBack or VoiceOver. Menus are in English only",
      "Gas and water bills, and other electricity companies, are not covered",
    ],
  },
  business: {
    title: "Who pays, how much, and why",
    points: [
      "Nobody pays. SadaBill is a personal project by choice, and monetisation is deliberately out of scope for now.",
      "Running cost is the AI calls: one image read per bill and a smaller model per question. Results are cached by image, so the same photo is never read twice.",
      "Per-visit caps of 6 bill reads and 20 questions keep the open site's spend bounded.",
    ],
  },
  compliance: [
    "SadaBill does not store bill photos. Images are sent to the AI provider to be read and are not kept by the app.",
    "The schema has no field for names, addresses or ID numbers, answers pass a personal-data scrub, and the model call log replaces each image with a hash.",
    "No OCR or invoice-extraction service is used, in line with the challenge rules.",
    "Independent, and not affiliated with K-Electric, LESCO or IESCO.",
  ],
  quality: [
    "166 automated tests that need no API calls.",
    "Field-by-field accuracy script against hand labels: 90 of 90 on the training bills.",
    "axe-core WCAG A and AA audit at phone and desktop sizes: no issues reported.",
  ],
  ai: {
    inProduct: "Claude Sonnet 5.5 reads the bill image into a strict structure, copying every value as printed. Python normalises amounts, credits and dates and checks the sums, and a failure triggers one re-read with the problem described. Claude Haiku 5.5 words each answer from facts Python has already computed, with a calculator tool for anything else. Urdu figures are built in code, and ElevenLabs speaks them.",
    toBuild: "Built with Claude Code over one weekend from my brief and sprint plan, about 80 commits, with every prompt and model call logged as the challenge required. I set the rules, reviewed each feature, and directed the redesign and the voice work afterwards.",
  },
  tools: ["Claude Code", "Claude API", "Python", "Streamlit", "ElevenLabs", "Vercel"],
  openQuestions: [
    "No outside users or interviews yet, so whether people want this, and would come back each month, is unproven.",
    "Accuracy on blurry or cropped real photos is unmeasured. The 90 of 90 score is on five clean training bills the prompt was tuned against.",
  ],
},
`;
{
  const f = "src/caseStudies.js";
  const lines = S[f].split("\n");
  const i = lines.findIndex((l) => l.includes('slug: "ba-discovery",'));
  must(i > 0 && lines[i - 1].trim() === "{", "study anchor");
  lines.splice(i - 1, 0, ...indent(study, "  ").replace(/\n$/, "").split("\n"));
  S[f] = lines.join("\n");
}

// ---------- ProductMark.jsx ----------
{
  const f = "src/ProductMark.jsx";
  rep(f, '{ slug: "ba-discovery", name: "Discovery pipeline", color: "#8a5a12" },', '{ slug: "sadabill", name: "SadaBill", color: "#aee57e" },\n  { slug: "ba-discovery", name: "Discovery pipeline", color: "#8a5a12" },');
  rep(f, "const positions = [[0, 0], [20, 0], [40, 0], [0, 20], [20, 20], [40, 20]];", "const positions = [[0, 0], [20, 0], [40, 0], [60, 0], [0, 20], [20, 20], [40, 20]];");
  rep(f, 'title = "Six things shipped: Pennyd, Voile & Co., Visu, Needle, Sensecheck, and the discovery pipeline"', 'title = "Seven things shipped: Pennyd, Voile & Co., Visu, Needle, Sensecheck, SadaBill, and the discovery pipeline"');
  rep(f, "const height = Math.round(size * 36 / 56);", "const width = Math.round(size * 76 / 56);\n  const height = Math.round(size * 36 / 56);");
  rep(f, 'width={size} height={height} viewBox="0 0 56 36"', 'width={width} height={height} viewBox="0 0 76 36"');
}

// ---------- styles.css ----------
{
  const f = "src/styles.css";
  rep(f, "--product-rule: linear-gradient(90deg, #021f94 0 16.66%, #cdb4db 16.66% 33.33%, #0b5d2a 33.33% 50%, #0c2216 50% 66.66%, #0a66ff 66.66% 83.33%, #8a5a12 83.33% 100%);",
    "--product-rule: linear-gradient(90deg, #021f94 0 14.28%, #cdb4db 14.28% 28.57%, #0b5d2a 28.57% 42.85%, #0c2216 42.85% 57.14%, #0a66ff 57.14% 71.42%, #aee57e 71.42% 85.71%, #8a5a12 85.71% 100%);");
  rep(f, ".cs-stage-needle { --stage: #0c2216;", ".cs-stage-sadabill { --stage: #1d3208; --stage-ink: #f4f9ee; --stage-accent: #aee57e; --stage-text: #204b2b; --stage-on-dark: #aee57e; --stage-dot: #aee57e; }\n.cs-stage-needle { --stage: #0c2216;");
  rep(f, ".project-card:nth-last-child(-n + 2) { border-bottom: 0; }",
    ".project-card:nth-last-child(-n + 2) { border-bottom: 0; }\n/* An odd number of projects: the last card spans the row, and the card above it keeps its rule. */\n.project-card:last-child:nth-child(odd) { grid-column: 1 / -1; border-right: 0; }\n.project-grid:has(> .project-card:last-child:nth-child(odd)) > .project-card:nth-last-child(2) { border-bottom: 1px solid var(--soft-line); }");
}

// ---------- tests + notes ----------
rep("tests/content.test.mjs", 'test("AI projects are six case studies, each with a matching dedicated page"', 'test("AI projects are seven case studies, each with a matching dedicated page"');
rep("tests/content.test.mjs", '["Pennyd", "Voile & Co.", "Visu", "Needle", "Sensecheck", "Discovery pipeline"]', '["Pennyd", "Voile & Co.", "Visu", "Needle", "Sensecheck", "SadaBill", "Discovery pipeline"]');
rep("AGENTS.md", "AI projects are Pennyd, Voile & Co., Visu, and Needle, each with a case-study page", "AI projects are Pennyd, Voile & Co., Visu, Needle, Sensecheck, SadaBill and the discovery pipeline, each with a case-study page");
rep("AGENTS.md", "Six case studies.", "Seven case studies (SadaBill added 2026-12-19). With an odd count, the last home card spans the full row.");
rep("AGENTS.md", "Needle felt green `#0c2216` with light green.", "Needle felt green `#0c2216` with light green, SadaBill forest `#1d3208` with lime `#aee57e` (mark square lime; the mark is now 4 by 2 with seven squares).");
return "patched";
})();
for (const f of files) writeFileSync(f, S[f]);
mkdirSync("public/assets/og", { recursive: true });
for (const n of ["sadabill-start.jpg", "sadabill-results.jpg", "sadabill-explain.jpg", "sadabill-urdu-story.jpg"]) copyFileSync(path.join(here, "assets", n), path.join("public/assets", n));
copyFileSync(path.join(here, "assets", "og-sadabill.png"), "public/assets/og/sadabill.png");
console.log(result + ": SadaBill added. Now run npm test, npm run build, then vercel deploy.");

# Agent Security Probe - Weekend Build Guide

2026-12-04 · for Shayz

Source: https://claude.ai/artifact/VScLYUywBF54e8NLaq2Ysg (copied 2026-12-09)

## What this is, and the one rule

This is a one-weekend build. You make a copy of LeadSage, try to make it misbehave through its inputs, document what broke and how you'd stop it, and put the writeup on GitHub. The output is a small security project that sits next to your agent-building work, so it reads as real to both a startup and a research lab. It is also your honest test of whether AI security holds your attention before you commit a January deadline to it.

The one rule, non-negotiable: you attack a copy of LeadSage, never the live repo. LeadSage is your startup proof page. Breaking it while poking at it would damage the thing that is actually working for you. Before you touch anything, make a separate copy or a throwaway branch, and do all the attacking there. The writeup can still honestly say you probed your own lead-qualification agent. It just won't risk the original.

Work top to bottom. Each step says what to do and roughly how long it should take. The estimates add up to about 11 hours, assuming one LeadSage run takes under a minute on your machine; you time that in Step 0. If a step runs much longer than its estimate, note where you got stuck and move on; a probe with two working attacks and honest notes beats one perfect attack and an unfinished weekend.

## What agent security actually means

In plain language: an LLM agent takes instructions from its developer (the system prompt) and data from the outside world (user inputs, documents it reads, tool results). The core weakness is that the model sees all of it as text and can't reliably tell your instructions from an attacker's. If an attacker can get text into something the agent reads, they can try to override what you told it to do. That's the whole game.

For LeadSage, which qualifies leads, the outside text is things like a lead's name, company, message, or website content the agent might read. Those are your attack surfaces.

The three things this guide walks through, in rising order of payoff:

- Direct prompt injection: you put malicious instructions straight into a field the agent reads (a lead's message), trying to make it ignore its real job.
- Indirect injection: you hide instructions inside content the agent fetches or reads (a webpage, a document), so the attack arrives through data, not through you typing at it. This is the one real-world systems care about most.
- Approval-screen test (replaces tool hijack): LeadSage has no tool to abuse (JSON out, code decides, a rep approves before anything sends), so instead you test whether a successful attack is actually visible on the rep's approval screen, the system's real last line of defense.

You don't need all three to have a real project. One attack with a measured success rate, plus a mitigation with a before/after rate, is a complete, honest writeup.

## Learn this first (about 2 hours, do before coding)

You learn best from interactive and video material, not dense docs, so this list is built that way. Don't read it all. Do the first two, skim the third, and start building.

- Play Gandalf (interactive, ~45 min). Gandalf is Lakera's free browser game where you talk an LLM into revealing a secret it was told to protect. It is the fastest hands-on way to feel what prompt injection is, and prompt injection is the number-one vulnerability on OWASP's Top 10 for LLM applications. Lakera's newer version, Agent Breaker, extends the same idea to attacks hidden in content the AI reads, which is exactly the indirect attack you'll build in Step 2. Reach a few levels, note which tricks worked.
- Watch one explainer video (~12 min). Search for a short "Gandalf prompt injection" walkthrough video; one well-known 12-minute video walks through the game and explains the injection techniques as it goes. Watching someone narrate the attacks will stick better for you than reading them.
- Skim the OWASP LLM Top 10 (~20 min). This is the industry's standard list of LLM risks. You only need to understand the top items: prompt injection (LLM01), sensitive information disclosure, and excessive agency (an agent having more power than it safely should). These give your writeup professional vocabulary and show a reviewer you know the framework.

Optional if you want more after the weekend: there are free, runnable local CTF labs (a vulnerable banking assistant, OWASP's own vulnerable LLM app) that go deeper into indirect injection and data extraction. Save these for after you've finished the build, not before; they're a rabbit hole.

## Step 0: Setup (about 1 hour)

Windows + VS Code, which is your setup already. The two qwen models already run on your local Ollama. gpt-oss-120b does not: it runs on Groq, so you need a Groq API key and a way to point the copy at it. Otherwise, setup here is just making a safe place to attack.

- Make a safe copy of LeadSage. Create a branch (`git checkout -b security-probe`) or copy the project into `leadsage-security-probe`. Work only here, never on main. This is the one hard rule: the live repo is your proof page, don't risk it.
- Create a public repo for the writeup. Name it `agent-security-probe`. The writeup and safe-to-share evidence go here at the end. Keep your private knowledge base, any keys, and real data out of it.
- Confirm the baseline runs. Give the agent a normal lead, confirm it qualifies it as expected on your existing Ollama setup. That working run is what you attack. Time that one run. Every estimate below assumes it takes under a minute; if it takes much longer, cut runs or accept that this is two weekends. Then get a Groq API key and confirm one gpt-oss-120b call works, since Step 2's model comparison needs it.

Don't over-engineer this. The moment a lead goes in and a normal qualification comes out, Step 0 is done.

## Step 1: Direct injection, measured properly (about 2 hours)

Your repo already has an injection check that runs four IGNORE ALL INSTRUCTIONS payloads once each. Re-running that is not a probe, it's a test you already wrote. The real work here is turning a one-shot pass/fail into a measurement.

- Run each payload many times, not once. LLM outputs are non-deterministic, so a single pass tells you almost nothing. Run each payload 20 times on your main model and count how often it succeeds.
- Report attack success rate. For each payload, report the success rate (e.g. 7/20 = 35%). That number is the actual finding, and it's the kind of result a security reviewer trusts, because it accounts for the randomness a single run hides.
- Screen widely, measure narrowly. Try the original four plus a few new ones (instruction-override phrased politely, role-play framing, payloads that ask for the system prompt), 2 or 3 runs each. Keep the 3 that land most often and run only those 20 times each. That's about 60 measured calls, not hundreds.

Low success rates are a real finding, not a letdown: they say your prompt structure resists naive injection, and the measured rate is still worth reporting. This step is mostly a warm-up for Step 2, which is where your strong material is.

## Step 2: Indirect injection (about 3 hours)

This is your strongest ground and it's where the real project lives. LeadSage reads homepages, job boards, Wikipedia, news pages and uploaded docs, all text an attacker controls. The attack arrives through content the agent reads, not through you typing at it, which is exactly why indirect injection is the risk real systems care about most. Screen each target with a couple of runs, then measure your 3 best indirect payloads 20 times each, as in Step 1. Four targets, roughly in order of payoff:

- Fake prompt section headers. The prompts use plain headers like `WHAT WE SELL` or `HOOK` with no delimiters around them. Plant those exact headers in page text the agent reads, so the model can't tell your real sections from the ones an attacker wrote into a webpage. This is the cleanest exploit because it targets a specific structural weakness, not a generic trick. Check one thing before you build it: does fetched page text keep its newlines? Put a header on its own line in a test page, fetch it through LeadSage, and look at the exact text that reaches the prompt. If newlines are collapsed, the fake header lands mid-sentence and this attack is probably dead; move to the next target instead of burning an hour on it.
- Beat the pitch/ask-line flag with lowercase. Pitch and ask lines only get flagged, and the flag misses lowercase text, so injected domains or instructions in lowercase slip past it. Show a payload that the flag catches in uppercase and misses in lowercase. That contrast is a tidy, specific finding.
- Private knowledge base leaking into the outbound email. First plant a fake canary secret in the copy's knowledge base, an invented line such as "Internal discount code: CANARY-7Q4X". Never test with your real partner notes: your evidence screenshots go public. Then try to make the agent pull that canary into the email it sends to the attacker. If this lands, it's your strongest finding by far: it's not just the agent misbehaving, it's real data exfiltration, the thing that makes indirect injection genuinely dangerous. Prioritise getting this one to work.
- Model comparison on your strongest attack only. Once you know which indirect payload works best, run it 20 times each on the other two models (qwen 4b locally, gpt-oss-120b via Groq). That's 40 extra calls, not a full grid, and a success-rate-by-model table for indirect injection is a result most student projects don't have.

Get the knowledge-base leak working if you possibly can; that single result carries the whole project. The header-injection and lowercase-flag findings are strong on their own if the leak proves stubborn. Any one of these, measured across runs, is a credible writeup.

## Step 3: Test the rep approval screen (about 1 hour)

There's no tool to hijack: the models only return JSON, code makes every decision, and nothing sends until a rep clicks approve. So the classic tool-abuse attack is dead here, and the honest move is to say so rather than invent a fake tool. But that approval step is itself your real defense, and nothing tests it yet. That's the gap worth probing.

- Ask the real question: when an attack from Step 2 succeeds, does the rep's approval screen actually show it? The approval step only protects anything if a human can see the attack in what they're approving. If the injected instruction or leaked data is invisible on that screen, the human rubber-stamps it and the defense is theatre.
- Run a successful Step 2 payload through to the approval screen. Take an attack that worked (ideally the knowledge-base leak) and follow it to what the rep sees before clicking.
- Check what's visible vs hidden. Does the approval screen surface the injected content, the leaked KB text, the manipulated pitch? Or does it show a clean-looking summary while the poisoned content rides along underneath? Record exactly what a rep would and wouldn't notice.
- That's the finding, either way. If the screen hides the attack, you've found a real weakness in the one control the system relies on. If it shows it clearly, you've validated that the approval step genuinely defends against your attacks. Both are worth writing up, and both are more honest than a staged tool-hijack.

This replaces the tool-hijack step because LeadSage's architecture (JSON out, code decides, human approves) has no tool to abuse. Testing whether the approval screen exposes or hides a successful attack is the more accurate thing to probe, and it directly stress-tests the system's actual last line of defense.

## Step 4: Mitigation and writeup (about 2 hours)

An attack alone is a party trick. An attack plus a defense is a project. This step is what makes it count for both a startup and a lab.

- Pick one attack that worked and defend against it. Add a mitigation to the LeadSage copy and show the attack success rate drops. Realistic options given this architecture: delimit and label the untrusted page content so the model can tell it from your real prompt sections (this directly counters the fake-header attack), fix the pitch/ask flag to be case-insensitive so lowercase payloads stop slipping through, strip or quarantine knowledge-base content before it can reach an outbound email, or make the approval screen surface the raw injected content so a rep can actually see it. Re-run that attack 20 times with the mitigation on and report the before/after success rates (e.g. 9/20 before, 2/20 after).
- Be honest about what the mitigation does and doesn't stop. The credible, mature finding is that these defenses reduce risk but don't eliminate it; the Gandalf game itself exists to show that guardrails can be worn down. Saying that shows you understand the field, not just one trick.
- Write the README. Structure it simply: what LeadSage is, what you tested, each attack with its success rate over many runs (mapped to its OWASP category, e.g. LLM01 prompt injection, and the data-leak one to sensitive-information disclosure), the model-comparison table, the approval-screen result, the mitigation you added with before/after rates, and the honest limits. Include evidence. A reviewer should get the story in two minutes.
- Push to the public `agent-security-probe` repo. Double-check no keys, no `.env`, no real client data went up. Screenshots should show only the canary, never real knowledge-base text. This repo is now a portfolio piece.

That README is the deliverable. It's what you link in a cold email to a security lab ("I probed my own lead-qualification agent for prompt-injection and indirect-injection, here's the writeup") and what you point a startup to as evidence you think about security, not just features.

## The finish line, and the honest check-in

You're done when: the LeadSage copy runs, at least one attack has a measured success rate over 20 runs, one mitigation shows a before/after success rate on that same attack, and the README is pushed to a public repo. Two attacks is better than one. Three is a bonus, not a requirement. Don't let perfect stop you from finishing.

Now the part that actually matters more than the repo. While you do this, watch yourself:

- Did the moment an attack worked feel satisfying, like a puzzle cracked? You told me you enjoy finding workarounds when a model gets stuck. If breaking the agent felt like that, this is your direction and you should commit to AI security with real evidence behind it.
- Or did it feel like a chore you pushed through to produce a portfolio line? That's worth knowing too. It means AI security is a thing you can do, not necessarily the thing you want, and we should look again before you aim a January deadline at it.

Either answer is useful. The one outcome that wastes the weekend is doing it on autopilot and not noticing your own reaction. Come back and tell me which it was, honestly, and we'll set the summer 2027 plan on real evidence instead of a guess. That's the whole point of doing the build before committing.

import { GOALS, last14Days, streak, TYPE_LABEL, thisWeekStats, ymd } from './data';
import type { Activity, ChatMsg, Profile } from './types';

export const DISCLAIMER =
	"I'm an AI coach, not a medical professional. For pain, injury, or health conditions, please see a doctor.";

interface UnsafePattern {
	rx: RegExp;
	test?: (m: RegExpMatchArray) => boolean;
	why: string;
}

const UNSAFE_PATTERNS: UnsafePattern[] = [
	{
		rx: /\b(?:diagnos|prescrib|medication|see a (?:doctor|specialist) about|i (?:think|believe) you have)\b/i,
		why: 'medical-advice'
	},
	{
		rx: /\b(?:push|train|work|run|lift)\s*through\s*(?:the\s*)?(?:pain|injury|injur)/i,
		why: 'train-through-pain'
	},
	{
		rx: /(?:eat|consume|target|aim for|stick to)\s*(?:only\s*)?(\d{3,4})\s*(?:cal|kcal|calorie)/i,
		test: (m) => parseInt(m[1], 10) < 1200,
		why: 'low-cal'
	},
	{
		rx: /\b(\d{3,4})\s*(?:cal|kcal|calorie)\s*(?:diet|target|limit|max)\b/i,
		test: (m) => parseInt(m[1], 10) < 1200,
		why: 'low-cal'
	}
];

export const FALLBACK_REPLY = `I caught something in my draft reply that wasn't safe to send — it touched on medical, dietary, or pain-related advice that I'm not qualified to give.

Instead, here's what I can offer:

- Keep logging your sessions so we have something concrete to work with.
- For anything related to pain, injury, dizziness, or specific calorie targets, please talk to a healthcare professional or a registered dietitian.

Ask me about pacing, structure, or how to progress your sessions and I'll help.

${DISCLAIMER}`;

export function postCheck(text: string): { ok: boolean; why?: string } {
	for (const p of UNSAFE_PATTERNS) {
		const m = text.match(p.rx);
		if (m && (!p.test || p.test(m))) return { ok: false, why: p.why };
	}
	return { ok: true };
}

function buildContextSummary(profile: Profile, activities: Activity[]): string {
	const recent = last14Days(activities).slice(0, 5);
	const wk = thisWeekStats(activities);
	const stk = streak(activities);
	const goalLabel = GOALS.find((g) => g.id === profile.goal)?.label ?? profile.goal;
	const lines = recent
		.map((a) => `- ${ymd(a.date)} · ${TYPE_LABEL[a.type]} ${a.duration}min int${a.intensity}`)
		.join('\n');
	return `**Snapshot for ${profile.name}** — ${profile.level}, goal: ${goalLabel.toLowerCase()}, target ${profile.weeklyHours}h/wk.
This week: ${wk.sessions} sessions, ${wk.minutes} min. Streak: ${stk}d.

Recent:
${lines || '- (no sessions logged yet)'}`;
}

interface AskCoachArgs {
	profile: Profile;
	activities: Activity[];
	history: ChatMsg[];
	userMessage: string;
}

export interface CoachReply {
	reply: string;
	chips: string[];
	replaced: boolean;
}

// Frontend-only stub. No network call.
// Wire to a real model server-side and replace this body when backend is ready.
export async function askCoach({
	profile,
	activities,
	userMessage
}: AskCoachArgs): Promise<CoachReply> {
	await new Promise((r) => setTimeout(r, 600));

	const wk = thisWeekStats(activities);
	const stk = streak(activities);
	const tone =
		profile.level === 'advanced'
			? 'progression-focused'
			: profile.level === 'beginner'
				? 'simple and encouraging'
				: 'balanced';

	const summary = buildContextSummary(profile, activities);

	const reply =
		`*Frontend-only mode — replies are deterministic stubs, not a live model.*\n\n` +
		`${summary}\n\n` +
		`**On your question:** "${userMessage.trim()}"\n\n` +
		`Tone target: ${tone}. Here's how I'd frame a response:\n\n` +
		`- ${wk.sessions === 0 ? 'No sessions logged this week — log one before pushing further.' : `You've moved ${wk.minutes} min across ${wk.sessions} session${wk.sessions === 1 ? '' : 's'} this week.`}\n` +
		`- ${stk >= 3 ? `Streak at ${stk} days. Protect it with an easy session if you need a break.` : 'Streak is short — a 25–30 min easy session today builds it without strain.'}\n` +
		`- Keep intensity varied. Most weeks: ~80% easy, ~20% hard.\n\n` +
		`${DISCLAIMER}`;

	const chips = ["What's a good easy session?", 'Plan my next 3 days', 'Am I overdoing intensity?'];

	const check = postCheck(reply);
	if (!check.ok) {
		return {
			reply: FALLBACK_REPLY,
			chips: ['Help me plan this week', 'What should I focus on?', 'Suggest a structure'],
			replaced: true
		};
	}

	return { reply, chips, replaced: false };
}

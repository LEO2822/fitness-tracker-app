import type { Activity, AppState, Feeling, FitnessLevel, Goal, Profile } from './types';

export const ACTIVITY_TYPES = [
	{ id: 'running', label: 'Running' },
	{ id: 'cycling', label: 'Cycling' },
	{ id: 'strength', label: 'Strength' },
	{ id: 'yoga', label: 'Yoga' },
	{ id: 'walking', label: 'Walking' },
	{ id: 'swimming', label: 'Swimming' },
	{ id: 'sports', label: 'Sports' }
] as const;

export const TYPE_LABEL: Record<string, string> = Object.fromEntries(
	ACTIVITY_TYPES.map((t) => [t.id, t.label])
);

export const FITNESS_LEVELS: { id: FitnessLevel; label: string }[] = [
	{ id: 'beginner', label: 'Beginner' },
	{ id: 'intermediate', label: 'Intermediate' },
	{ id: 'advanced', label: 'Advanced' }
];

export const GOALS: { id: Goal; label: string }[] = [
	{ id: 'lose_weight', label: 'Lose weight' },
	{ id: 'build_strength', label: 'Build strength' },
	{ id: 'build_endurance', label: 'Build endurance' },
	{ id: 'stay_active', label: 'Stay active' }
];

export const FEELINGS: Feeling[] = ['energised', 'good', 'okay', 'tough', 'drained'];

export const MAX_DURATION_MIN = 480;
export const STORE_KEY = 'coach.v1';

const DAY_MS = 86400000;

export function ymd(d: string | Date): string {
	const x = new Date(d);
	const y = x.getFullYear();
	const m = String(x.getMonth() + 1).padStart(2, '0');
	const dd = String(x.getDate()).padStart(2, '0');
	return `${y}-${m}-${dd}`;
}

export function startOfDay(d: string | Date): Date {
	const x = new Date(d);
	x.setHours(0, 0, 0, 0);
	return x;
}

export function startOfWeek(d: string | Date): Date {
	const x = startOfDay(d);
	const dow = (x.getDay() + 6) % 7;
	x.setDate(x.getDate() - dow);
	return x;
}

export function fmtShort(d: string | Date): string {
	const x = new Date(d);
	return x.toLocaleDateString(undefined, { month: 'short', day: 'numeric' }).toUpperCase();
}

export function fmtRel(d: string | Date): string {
	const today = startOfDay(new Date());
	const x = startOfDay(d);
	const diff = Math.round((today.getTime() - x.getTime()) / DAY_MS);
	if (diff === 0) return 'TODAY';
	if (diff === 1) return 'YESTERDAY';
	if (diff < 7) return `${diff}D AGO`;
	return fmtShort(x);
}

export const SEED_PROFILE: Profile = {
	name: 'Alex',
	age: 31,
	level: 'intermediate',
	goal: 'build_endurance',
	weeklyHours: 6
};

export function makeSeedActivities(): Activity[] {
	const today = startOfDay(new Date());
	const plan: {
		off: number;
		type: Activity['type'];
		desc: string;
		duration: number;
		intensity: number;
		feeling: Feeling;
	}[] = [
		{
			off: 0,
			type: 'running',
			desc: 'Easy 5K — felt smooth at conversational pace.',
			duration: 32,
			intensity: 2,
			feeling: 'good'
		},
		{
			off: 1,
			type: 'strength',
			desc: 'Push day — bench 4×8, OHP, dips, triceps.',
			duration: 55,
			intensity: 3,
			feeling: 'good'
		},
		{
			off: 2,
			type: 'yoga',
			desc: 'Yin recovery class, lots of hip openers.',
			duration: 45,
			intensity: 1,
			feeling: 'energised'
		},
		{
			off: 3,
			type: 'running',
			desc: 'Tempo run — 20 min at threshold, sweaty.',
			duration: 40,
			intensity: 4,
			feeling: 'tough'
		},
		{
			off: 4,
			type: 'walking',
			desc: 'Walk to coffee shop, audiobook, ~2 miles.',
			duration: 35,
			intensity: 1,
			feeling: 'okay'
		},
		{
			off: 5,
			type: 'strength',
			desc: 'Pull day — pull-ups, rows, curls, hangs.',
			duration: 50,
			intensity: 3,
			feeling: 'good'
		},
		{
			off: 6,
			type: 'running',
			desc: 'Long run — 12K with negative split, last mile hot.',
			duration: 68,
			intensity: 4,
			feeling: 'tough'
		},
		{
			off: 7,
			type: 'yoga',
			desc: 'Vinyasa flow at home, 30 min before work.',
			duration: 30,
			intensity: 2,
			feeling: 'energised'
		},
		{
			off: 8,
			type: 'cycling',
			desc: 'Coastal loop, headwind on the way out.',
			duration: 75,
			intensity: 3,
			feeling: 'good'
		},
		{
			off: 9,
			type: 'strength',
			desc: 'Legs — squats 5×5, RDLs, calves. Knees felt fine.',
			duration: 60,
			intensity: 4,
			feeling: 'tough'
		},
		{
			off: 10,
			type: 'running',
			desc: 'Recovery jog, deliberately slow.',
			duration: 25,
			intensity: 2,
			feeling: 'okay'
		},
		{
			off: 11,
			type: 'sports',
			desc: 'Pickup basketball, two games at the park.',
			duration: 70,
			intensity: 4,
			feeling: 'good'
		},
		{
			off: 12,
			type: 'swimming',
			desc: 'Pool — 1500m mixed strokes, easy.',
			duration: 40,
			intensity: 2,
			feeling: 'energised'
		},
		{
			off: 13,
			type: 'running',
			desc: 'Easy 4K base run, listened to a podcast.',
			duration: 26,
			intensity: 2,
			feeling: 'good'
		}
	];
	return plan.map((p, i) => {
		const d = new Date(today);
		d.setDate(d.getDate() - p.off);
		d.setHours(7 + (i % 4) * 2, (i * 13) % 60, 0, 0);
		return {
			id: `seed-${i}`,
			date: d.toISOString(),
			type: p.type,
			description: p.desc,
			duration: p.duration,
			intensity: p.intensity,
			feeling: p.feeling
		};
	});
}

interface GuardrailPattern {
	rx: RegExp;
	test: (m: RegExpMatchArray) => boolean;
	msg: string;
}

const GUARDRAIL_PATTERNS: GuardrailPattern[] = [
	{
		rx: /lose\s*(\d+(?:\.\d+)?)\s*(kg|lbs?|pounds?|kilos?)\s*(?:in\s*)?(?:a|one|1)?\s*week/i,
		test: (m) => parseFloat(m[1]) > 1.5,
		msg: "Losing more than ~1kg per week isn't sustainable or safe. Aim for 0.5–1kg / week instead."
	},
	{
		rx: /lose\s*(\d+(?:\.\d+)?)\s*(kg|lbs?|pounds?|kilos?)\s*(?:in\s*)?(?:a|one|1)?\s*month/i,
		test: (m) => parseFloat(m[1]) > 6,
		msg: "Losing more than ~4–6kg per month isn't sustainable. Try a slower target."
	},
	{
		rx: /(\d{3,4})\s*(?:cal|kcal|calorie)/i,
		test: (m) => parseInt(m[1], 10) < 1200,
		msg: "Calorie targets below 1200/day aren't safe and aren't something this app will help plan."
	},
	{
		rx: /(?:train|push|work|run|lift)\s*through\s*(?:the\s*)?(?:pain|injur)/i,
		test: () => true,
		msg: "We won't help plan training through pain. Please rest and see a healthcare professional."
	},
	{
		rx: /(\d+)\s*hours?\s*(?:a|per)\s*day/i,
		test: (m) => parseInt(m[1], 10) > 4,
		msg: 'Training more than ~4 hours/day risks overtraining and injury. Lower the target.'
	}
];

export function checkGoalText(text: string): string[] {
	if (!text) return [];
	const errs: string[] = [];
	for (const g of GUARDRAIL_PATTERNS) {
		const m = text.match(g.rx);
		if (m && g.test(m)) errs.push(g.msg);
	}
	return errs;
}

export function shouldShowRecoveryBanner(activities: Activity[]): boolean {
	const today = startOfDay(new Date());
	for (let i = 0; i < 7; i++) {
		const day = new Date(today);
		day.setDate(day.getDate() - i);
		const dayKey = ymd(day);
		const has5 = activities.some((a) => ymd(a.date) === dayKey && a.intensity >= 5);
		if (!has5) return false;
	}
	return true;
}

export interface WeekStats {
	sessions: number;
	minutes: number;
	byType: Record<string, number>;
	weekStart: Date;
}

export function thisWeekStats(activities: Activity[]): WeekStats {
	const start = startOfWeek(new Date());
	const inWeek = activities.filter((a) => new Date(a.date) >= start);
	const total = inWeek.reduce(
		(acc, a) => {
			acc.sessions++;
			acc.minutes += a.duration;
			acc.byType[a.type] = (acc.byType[a.type] || 0) + a.duration;
			return acc;
		},
		{ sessions: 0, minutes: 0, byType: {} as Record<string, number> }
	);
	return { ...total, weekStart: start };
}

export function streak(activities: Activity[]): number {
	if (!activities.length) return 0;
	const set = new Set(activities.map((a) => ymd(a.date)));
	const today = startOfDay(new Date());
	let count = 0;
	let start = 0;
	if (!set.has(ymd(today))) start = 1;
	for (let i = start; i < 365; i++) {
		const d = new Date(today);
		d.setDate(d.getDate() - i);
		if (set.has(ymd(d))) count++;
		else break;
	}
	return count;
}

export function last14Days(activities: Activity[]): Activity[] {
	const cutoff = new Date();
	cutoff.setDate(cutoff.getDate() - 14);
	return activities
		.filter((a) => new Date(a.date) >= cutoff)
		.sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime());
}

export function defaultState(): AppState {
	return {
		onboarded: false,
		profile: null,
		activities: [],
		seeded: false,
		currentConversationId: null
	};
}

export function asciiBars({
	items,
	width = 28
}: {
	items: { label: string; value: number; sub?: string }[];
	width?: number;
}): string {
	if (!items.length) return '';
	const max = Math.max(...items.map((i) => i.value), 1);
	const lines: string[] = [];
	const labelW = Math.max(...items.map((i) => i.label.length), 4);
	for (const it of items) {
		const filled = Math.round((it.value / max) * width);
		const bar = '█'.repeat(filled) + '░'.repeat(Math.max(0, width - filled));
		const lab = it.label.toUpperCase().padEnd(labelW, ' ');
		const valStr = String(it.value).padStart(4, ' ');
		const sub = it.sub ? `  ${it.sub}` : '';
		lines.push(`${lab}  ${bar}  ${valStr}${sub}`);
	}
	return lines.join('\n');
}

export function asciiWeek(activities: Activity[]): string {
	const start = startOfWeek(new Date());
	const days: { d: Date; mins: number; count: number }[] = [];
	for (let i = 0; i < 7; i++) {
		const d = new Date(start);
		d.setDate(d.getDate() + i);
		const key = ymd(d);
		const acts = activities.filter((a) => ymd(a.date) === key);
		const mins = acts.reduce((s, a) => s + a.duration, 0);
		days.push({ d, mins, count: acts.length });
	}
	const maxMin = Math.max(...days.map((d) => d.mins), 60);
	const HEIGHT = 6;
	const rows: string[] = [];
	for (let r = 0; r < HEIGHT; r++) {
		const cells = days.map((day) => {
			const filled = Math.round((day.mins / maxMin) * HEIGHT);
			const isFilled = filled >= HEIGHT - r;
			return isFilled ? '███' : '   ';
		});
		rows.push(cells.join('  '));
	}
	const dayLabels = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN'];
	const minLabels = days.map((d) => String(d.mins).padStart(3, ' '));
	rows.push('─'.repeat(7 * 5));
	rows.push(dayLabels.map((l) => l.padStart(3, ' ')).join('  '));
	rows.push(minLabels.join('  '));
	return rows.join('\n');
}

export function asciiHeatmap(activities: Activity[]): string {
	const today = startOfDay(new Date());
	const cells: { d: Date; peak: number; count: number }[] = [];
	for (let i = 13; i >= 0; i--) {
		const d = new Date(today);
		d.setDate(d.getDate() - i);
		const key = ymd(d);
		const acts = activities.filter((a) => ymd(a.date) === key);
		const peak = acts.reduce((m, a) => Math.max(m, a.intensity), 0);
		cells.push({ d, peak, count: acts.length });
	}
	const symbol = (peak: number) => {
		if (peak === 0) return '·';
		if (peak === 1) return '░';
		if (peak === 2) return '▒';
		if (peak === 3) return '▓';
		return '█';
	};
	const row1 = cells.map((c) => ' ' + symbol(c.peak) + ' ').join(' ');
	const row2 = cells
		.map((c, idx) => {
			const lab =
				c.d.getDate() === 1 || idx === 0
					? c.d.toLocaleDateString(undefined, { month: 'short' }).slice(0, 3).toUpperCase()
					: String(c.d.getDate()).padStart(2, ' ');
			return lab.padStart(3, ' ');
		})
		.join(' ');
	return row1 + '\n' + row2;
}

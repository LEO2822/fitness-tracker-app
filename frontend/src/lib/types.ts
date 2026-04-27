export type ActivityType =
	| 'running'
	| 'cycling'
	| 'strength'
	| 'yoga'
	| 'walking'
	| 'swimming'
	| 'sports';

export type FitnessLevel = 'beginner' | 'intermediate' | 'advanced';

export type Goal = 'lose_weight' | 'build_strength' | 'build_endurance' | 'stay_active';

export type Feeling = 'energised' | 'good' | 'okay' | 'tough' | 'drained';

export interface Activity {
	id: string;
	date: string;
	type: ActivityType;
	description: string;
	duration: number;
	intensity: number;
	feeling: Feeling;
}

export interface Profile {
	name: string;
	age: number;
	level: FitnessLevel;
	goal: Goal;
	goalDetail?: string;
	weeklyHours: number;
}

export interface AppState {
	onboarded: boolean;
	profile: Profile | null;
	activities: Activity[];
	seeded: boolean;
}

export interface ChatMsg {
	id?: string;
	conversationId?: string;
	role: 'user' | 'coach';
	content: string;
	plan?: CoachPlan;
	chips?: string[];
	safety?: {
		safe: boolean;
		reason?: string;
	};
	replaced?: boolean;
	error?: boolean;
}

export interface CoachPlan {
	focus: string;
	next_steps: string[];
	cautions: string[];
}

export interface CoachConversation {
	id: string;
	title: string;
	updatedAt: string;
	messageCount: number;
}

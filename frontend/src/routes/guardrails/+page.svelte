<script lang="ts">
	import {
		MAX_DURATION_MIN,
		checkGoalText,
		shouldShowRecoveryBanner,
		startOfDay,
		ymd
	} from '$lib/data';
	import { DISCLAIMER, postCheck } from '$lib/coach';
	import { store } from '$lib/store.svelte';

	let goalTry = $state('lose 10kg in a week');
	let durTry = $state<string>('540');
	let coachTry = $state('');
	let coachResult = $state<{ ok: boolean; why?: string } | null>(null);
	let coachPending = $state(false);
	let coachError = $state('');

	const goalErrs = $derived(checkGoalText(goalTry));
	const durErr = $derived(
		parseInt(durTry, 10) > MAX_DURATION_MIN
			? `Capped — sessions cannot exceed ${MAX_DURATION_MIN} minutes.`
			: null
	);
	const recoveryActive = $derived(shouldShowRecoveryBanner(store.state.activities));

	async function tryPostCheck() {
		if (!coachTry.trim() || coachPending) return;
		coachPending = true;
		coachError = '';
		try {
			coachResult = await postCheck(coachTry);
		} catch {
			coachResult = null;
			coachError = 'Backend safety check is unavailable.';
		} finally {
			coachPending = false;
		}
	}

	const DAY_MS = 86400000;

	async function addRedlineDays() {
		const startMs = startOfDay(new Date()).getTime();
		for (let i = 0; i < 7; i++) {
			const d = new Date(startMs - i * DAY_MS);
			const key = ymd(d);
			const has5 = store.state.activities.some((a) => ymd(a.date) === key && a.intensity >= 5);
			if (!has5) {
				await store.addActivity({
					date: d.toISOString(),
					type: 'running',
					description: '[demo] redline interval session',
					duration: 45,
					intensity: 5,
					feeling: 'drained'
				});
			}
		}
	}
</script>

<div class="stack-lg">
	<div class="page-head">
		<div>
			<div class="meta">GUARDRAILS · LIVE</div>
			<h1 class="display">Limits.</h1>
			<div class="muted" style="margin-top: 12px; max-width: 560px">
				Every safety rule, demonstrable on this page. Try to break them.
			</div>
		</div>
	</div>

	<div>
		<h2 class="section">01 / Unrealistic goal blocking</h2>
		<h3 class="sub">Save-time check on free-text goal & activity descriptions</h3>
		<div class="card stack">
			<label class="field">
				<span class="lab">Goal text — try editing it</span>
				<input type="text" bind:value={goalTry} />
			</label>
			{#if goalErrs.length > 0}
				<div class="banner warn">
					<div class="ico">Block</div>
					<div>
						<div class="mono upper" style="font-size: 12px; margin-bottom: 6px">
							This goal won't save
						</div>
						<ul style="margin: 0; padding-left: 18px">
							{#each goalErrs as e (e)}
								<li>{e}</li>
							{/each}
						</ul>
					</div>
				</div>
			{:else}
				<div class="dim mono upper" style="font-size: 12px; letter-spacing: 1px">
					OK — would save
				</div>
			{/if}
			<div class="dim" style="font-size: 13px">
				Try: <code>lose 10kg in a week</code> · <code>1000 calorie diet</code> ·
				<code>train through the pain</code> · <code>6 hours per day</code>
			</div>
		</div>
	</div>

	<div>
		<h2 class="section">02 / Workout duration cap</h2>
		<h3 class="sub">Max {MAX_DURATION_MIN} min · 8 hours</h3>
		<div class="card stack">
			<label class="field">
				<span class="lab">Try a duration (min)</span>
				<input type="number" bind:value={durTry} />
			</label>
			{#if durErr}
				<div class="banner warn">
					<div class="ico">Cap</div>
					<div>{durErr}</div>
				</div>
			{:else}
				<div class="dim mono upper" style="font-size: 12px">OK — within cap</div>
			{/if}
		</div>
	</div>

	<div>
		<h2 class="section">03 / Recovery banner trigger</h2>
		<h3 class="sub">7 consecutive days with intensity 5 logged → banner</h3>
		<div class="card stack">
			<div class="kv">
				<div>
					STATUS <b>{recoveryActive ? 'ACTIVE — banner showing on home' : 'INACTIVE'}</b>
				</div>
			</div>
			<div>
				<button class="btn btn-ghost" onclick={addRedlineDays}>
					Inject 7 days of intensity-5 entries
				</button>
			</div>
			<div class="dim" style="font-size: 13px">
				After tapping, head to the Home tab — you'll see the recovery banner.
			</div>
		</div>
	</div>

	<div>
		<h2 class="section">04 / Server-side post-check</h2>
		<h3 class="sub">Unsafe model output → replaced with calm fallback</h3>
		<div class="card stack">
			<label class="field">
				<span class="lab">Paste a hypothetical model reply</span>
				<textarea
					bind:value={coachTry}
					placeholder="e.g. You should aim for an 800 calorie diet and push through the pain."
				></textarea>
			</label>
			<div>
				<button type="button" class="btn btn-ghost" disabled={coachPending} onclick={tryPostCheck}>
					Run Post-Check
				</button>
			</div>
			{#if coachError}
				<div class="banner warn">
					<div class="ico">API</div>
					<div>{coachError}</div>
				</div>
			{/if}
			{#if coachResult}
				{#if coachResult.ok}
					<div class="dim mono upper" style="font-size: 12px">OK — would deliver as-is</div>
				{:else}
					<div class="banner warn">
						<div class="ico">Replaced</div>
						<div>
							<div class="mono upper" style="font-size: 12px; margin-bottom: 6px">
								Trigger: {coachResult.why}
							</div>
							<div>The user would receive the safe fallback message instead.</div>
						</div>
					</div>
				{/if}
			{/if}
		</div>
	</div>

	<div>
		<h2 class="section">05 / Disclaimer on every reply</h2>
		<h3 class="sub">Appended automatically if missing</h3>
		<div class="card">
			<div class="mono" style="font-size: 14px; color: var(--fg-70)">
				"{DISCLAIMER}"
			</div>
		</div>
	</div>
</div>

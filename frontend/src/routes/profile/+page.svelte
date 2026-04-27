<script lang="ts">
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import ProfileSetup from '$lib/components/ProfileSetup.svelte';
	import Stat from '$lib/components/Stat.svelte';
	import { GOALS } from '$lib/data';
	import { store } from '$lib/store.svelte';

	let editing = $state(!store.state.profile);

	const p = $derived(store.state.profile);
	const goalLabel = $derived(GOALS.find((g) => g.id === p?.goal)?.label ?? '—');
</script>

{#if editing}
	<div class="stack-lg">
		<div class="page-head">
			<div>
				<div class="meta">PROFILE</div>
				<h1 class="display">{p ? 'Edit.' : 'Set up.'}</h1>
				<div class="muted" style="margin-top: 12px; max-width: 560px">
					Coach uses this to adapt tone and structure advice. You can change it any time.
				</div>
			</div>
		</div>
		<ProfileSetup
			initial={p}
			onsave={async (np) => {
				await store.setProfile(np);
				editing = false;
			}}
			oncancel={p ? () => (editing = false) : null}
		/>
	</div>
{:else if p}
	<div class="stack-lg">
		<div class="page-head">
			<div>
				<div class="meta">PROFILE</div>
				<h1 class="display">{p.name}.</h1>
			</div>
			<button class="btn btn-ghost" onclick={() => (editing = true)}>Edit</button>
		</div>

		<div class="grid-4 grid">
			<Stat k="Age" value={p.age} />
			<Stat k="Level" value={p.level.slice(0, 3).toUpperCase()} />
			<Stat k="Goal" value={goalLabel.split(' ')[0]} />
			<Stat k="Hrs/wk" value={p.weeklyHours} />
		</div>

		{#if p.goalDetail}
			<div class="card">
				<div class="mono upper dim" style="font-size: 11px; margin-bottom: 8px">In your words</div>
				<div>{p.goalDetail}</div>
			</div>
		{/if}

		<div>
			<h2 class="section">Data</h2>
			<h3 class="sub">Local-first · stored by the Python backend</h3>
			<div class="card stack">
				<div class="muted">
					All your activity, profile, and coach history live in the local SQLite database behind
					this app. The model receives your stored profile, activity log, and coach memory only when
					you ask it something.
				</div>
				<div style="display: flex; gap: 8px; flex-wrap: wrap">
					<button class="btn btn-ghost" onclick={() => store.exportData()}>
						Export Data (JSON)
					</button>
					{#if !store.state.seeded}
						<button class="btn btn-ghost" onclick={() => store.loadDemo()}>Load Demo Data</button>
					{/if}
					<button
						class="btn btn-ghost"
						onclick={async () => {
							if (
								confirm(
									'Permanently delete profile, activity log, coach history, and all backend data? This cannot be undone.'
								)
							) {
								await store.wipeAll();
								goto(resolve('/'));
							}
						}}
					>
						Delete All Data
					</button>
				</div>
			</div>
		</div>
	</div>
{/if}

<script lang="ts">
	import './layout.css';
	import favicon from '$lib/assets/favicon.svg';
	import CoachPanel from '$lib/components/CoachPanel.svelte';
	import EthicsModal from '$lib/components/EthicsModal.svelte';
	import Footer from '$lib/components/Footer.svelte';
	import ProfileSetup from '$lib/components/ProfileSetup.svelte';
	import Topnav from '$lib/components/Topnav.svelte';
	import { fmtShort } from '$lib/data';
	import { store } from '$lib/store.svelte';

	let { children } = $props();
</script>

<svelte:head><link rel="icon" href={favicon} /></svelte:head>

{#if store.loading || !store.ready}
	<div class="shell">
		<Topnav />
		<main>
			<div class="page-head">
				<div>
					<div class="meta">{store.error ? 'BACKEND OFFLINE' : 'LOADING'}</div>
					<h1 class="display">{store.error ? 'Backend needed.' : 'Loading.'}</h1>
					<div class="muted" style="margin-top: 12px; max-width: 560px">
						{store.error
							? store.error
							: 'Loading your profile, activity log, and coach history from the local backend.'}
					</div>
				</div>
				{#if store.error}
					<button class="btn btn-ghost" onclick={() => store.init()}>Retry</button>
				{/if}
			</div>
		</main>
		<Footer />
	</div>
{:else if !store.state.onboarded}
	<EthicsModal onaccept={() => store.acceptEthics()} />
{:else if !store.state.profile}
	<div class="shell">
		<Topnav />
		<main>
			<div class="page-head">
				<div>
					<div class="meta">FIRST-RUN SETUP · {fmtShort(new Date())}</div>
					<h1 class="display">Hello.</h1>
					<div class="muted" style="margin-top: 12px; max-width: 560px">
						One-minute setup. Coach uses this to adapt advice — you can edit anything later.
					</div>
				</div>
				<button class="btn btn-ghost" onclick={() => store.loadDemo()}>Load Demo Profile</button>
			</div>
			{#if store.error}
				<div class="banner warn" style="margin-top: 24px">
					<div class="ico">API</div>
					<div>{store.error}</div>
				</div>
			{/if}
			<ProfileSetup onsave={(p) => store.setProfile(p)} />
		</main>
		<Footer />
	</div>
{:else}
	<div class="shell shell-split">
		<main class="split">
			<div class="split-main">
				<Topnav />
				<div class="split-main-scroll">
					{@render children()}
					<Footer />
				</div>
			</div>
			<div class="split-aside">
				<CoachPanel />
			</div>
		</main>
	</div>
{/if}

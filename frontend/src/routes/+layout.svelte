<script lang="ts">
	import './layout.css';
	import { env } from '$env/dynamic/public';
	import favicon from '$lib/assets/favicon.svg';
	import { createBackendProbe } from '$lib/backend.svelte';
	import BackendLoading from '$lib/components/BackendLoading.svelte';
	import BackendOffline from '$lib/components/BackendOffline.svelte';
	import CoachPanel from '$lib/components/CoachPanel.svelte';
	import EthicsModal from '$lib/components/EthicsModal.svelte';
	import Footer from '$lib/components/Footer.svelte';
	import ProfileSetup from '$lib/components/ProfileSetup.svelte';
	import Topnav from '$lib/components/Topnav.svelte';
	import { fmtShort } from '$lib/data';
	import { store } from '$lib/store.svelte';

	let { children } = $props();

	const apiBase = env.PUBLIC_API_BASE_URL || 'http://localhost:8000';
	const backend = createBackendProbe({
		url: `${apiBase}/health`,
		timeoutMs: 3000,
		pollIntervalMs: 5000
	});

	$effect(() => {
		void backend.start();
		return () => backend.stop();
	});
</script>

<svelte:head><link rel="icon" href={favicon} /></svelte:head>

{#if backend.state === 'loading'}
	<div class="shell">
		<Topnav />
		<main>
			<BackendLoading />
		</main>
		<Footer />
	</div>
{:else if backend.state === 'offline'}
	<div class="shell">
		<Topnav />
		<main>
			<BackendOffline onretry={() => void backend.retry()} />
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

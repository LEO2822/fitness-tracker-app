<script lang="ts">
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import { store } from '$lib/store.svelte';

	type Route = '/' | '/log' | '/progress' | '/guardrails' | '/profile';

	const TABS: { id: string; route: Route; label: string; num: string }[] = [
		{ id: 'home', route: '/', label: 'Home', num: '01' },
		{ id: 'log', route: '/log', label: 'Log', num: '02' },
		{ id: 'progress', route: '/progress', label: 'Progress', num: '03' },
		{ id: 'guardrails', route: '/guardrails', label: 'Guardrails', num: '04' },
		{ id: 'profile', route: '/profile', label: 'Profile', num: '05' }
	];

	function isActive(route: Route, pathname: string): boolean {
		if (route === '/') return pathname === '/';
		return pathname === route || pathname.startsWith(route + '/');
	}

	async function onLogout() {
		const ok = confirm(
			'Log out and clear all local data on this device? Profile, activity log, and chat history will be removed.'
		);
		if (!ok) return;
		store.wipeAll();
		await goto(resolve('/'));
	}
</script>

<nav class="topnav">
	<div class="brand">
		<span class="brand-mark"></span>
		<span>Coach</span>
	</div>
	<div class="tabs">
		{#each TABS as t (t.id)}
			<a class="tab" class:active={isActive(t.route, page.url.pathname)} href={resolve(t.route)}>
				<span class="num">{t.num}</span>
				<span>{t.label}</span>
			</a>
		{/each}
	</div>
	<button
		type="button"
		class="topnav-logout"
		onclick={onLogout}
		aria-label="Log out and clear local data"
	>
		Log out
	</button>
</nav>

<style>
	.topnav-logout {
		margin-left: auto;
		padding: 0;
		font-size: 11px;
		letter-spacing: 1px;
		text-transform: uppercase;
		font-family: inherit;
		color: inherit;
		background: transparent;
		border: 0;
		cursor: pointer;
		opacity: 0.6;
	}
</style>

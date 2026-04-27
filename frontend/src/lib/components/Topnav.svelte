<script lang="ts">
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
	{#if store.ready && store.state.onboarded}
		<div class="right">
			<button class="btn btn-link nav-logout" type="button" onclick={() => store.logout()}>
				Logout
			</button>
		</div>
	{/if}
</nav>

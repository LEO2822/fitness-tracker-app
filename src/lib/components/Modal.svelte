<script lang="ts">
	import type { Snippet } from 'svelte';

	interface Props {
		dismissible?: boolean;
		onclose?: () => void;
		children: Snippet;
	}

	let { dismissible = true, onclose, children }: Props = $props();

	function handleKey(e: KeyboardEvent) {
		if (dismissible && e.key === 'Escape') onclose?.();
	}

	function handleScrim() {
		if (dismissible) onclose?.();
	}
</script>

<svelte:window onkeydown={handleKey} />

<div
	class="scrim"
	role="presentation"
	onclick={handleScrim}
	onkeydown={(e) => e.key === 'Enter' && handleScrim()}
>
	<div
		class="modal"
		role="dialog"
		aria-modal="true"
		tabindex="-1"
		onclick={(e) => e.stopPropagation()}
		onkeydown={(e) => e.stopPropagation()}
	>
		{@render children()}
	</div>
</div>

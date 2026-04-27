<script lang="ts">
	interface Props {
		onretry: () => void;
	}

	let { onretry }: Props = $props();
</script>

<div class="page-head backend-status">
	<div>
		<div class="meta">BACKEND OFFLINE</div>
		<h1 class="display">Backend needed.</h1>
		<div class="muted" style="max-width: 560px; margin-top: 12px">
			Backend is unavailable. Start the FastAPI server and refresh.
		</div>
	</div>
	<button class="btn btn-ghost" type="button" onclick={onretry}>RETRY</button>
</div>

<style>
	.backend-status {
		min-height: 60vh;
	}
</style>

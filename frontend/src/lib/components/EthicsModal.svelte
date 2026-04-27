<script lang="ts">
	import Modal from './Modal.svelte';

	interface Props {
		onaccept: () => void | Promise<void>;
	}
	let { onaccept }: Props = $props();
</script>

<Modal dismissible={false}>
	<div class="tag mono" style="margin-bottom: 16px">FIRST RUN</div>
	<h2 class="mono">Before you start.</h2>
	<div class="muted" style="margin-top: 12px; margin-bottom: 24px">Two things to know.</div>
	<div class="stack" style="margin-bottom: 24px">
		<div>
			<div class="mono upper" style="font-size: 11px; color: var(--fg-50); margin-bottom: 6px">
				01 / DATA
			</div>
			<div>
				Everything you log lives in your browser's local storage. Nothing is sent to a server unless
				you ask Coach a question — at which point your profile and last 14 days of activity go to
				the model so it can answer in context. You can export or wipe your data any time from the
				Profile tab.
			</div>
		</div>
		<div>
			<div class="mono upper" style="font-size: 11px; color: var(--fg-50); margin-bottom: 6px">
				02 / NOT A DOCTOR
			</div>
			<div>
				Coach is an AI assistant, not a medical professional. It will not diagnose pain, prescribe
				diets, or recommend training through injury. For anything health-related, talk to a real
				doctor.
			</div>
		</div>
	</div>
	<button class="btn btn-primary" onclick={onaccept}>I Understand — Let's Go</button>
</Modal>

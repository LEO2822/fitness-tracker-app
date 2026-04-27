import { fireEvent, render, screen } from '@testing-library/svelte';
import { describe, expect, it, vi } from 'vitest';

import BackendOffline from './BackendOffline.svelte';

describe('BackendOffline', () => {
	it('renders the offline copy and the retry call to action', () => {
		render(BackendOffline, { onretry: () => {} });

		expect(screen.getByText('BACKEND OFFLINE')).toBeInTheDocument();
		expect(screen.getByText('Backend needed.')).toBeInTheDocument();
		expect(
			screen.getByText(/Backend is unavailable\. Start the FastAPI server and refresh\./i)
		).toBeInTheDocument();
		expect(screen.getByRole('button', { name: /retry/i })).toBeInTheDocument();
	});

	it('invokes onretry when the retry button is clicked', async () => {
		const onretry = vi.fn();
		render(BackendOffline, { onretry });

		await fireEvent.click(screen.getByRole('button', { name: /retry/i }));

		expect(onretry).toHaveBeenCalledTimes(1);
	});
});

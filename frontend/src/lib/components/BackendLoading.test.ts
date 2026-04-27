import { render, screen } from '@testing-library/svelte';
import { describe, expect, it } from 'vitest';

import BackendLoading from './BackendLoading.svelte';

describe('BackendLoading', () => {
	it('renders the loading copy', () => {
		render(BackendLoading);

		expect(screen.getByText('LOADING')).toBeInTheDocument();
		expect(screen.getByText('Loading.')).toBeInTheDocument();
		expect(
			screen.getByText(
				/Loading your profile, activity log, and coach history from the local backend\./i
			)
		).toBeInTheDocument();
	});
});

const form = document.getElementById('resizeForm');
const preview = document.getElementById('preview');

form.addEventListener('submit', async (e) => {
	e.preventDefault();
	preview.innerHTML = '';
	const data = new FormData(form);
	// Checkbox handling
	data.set('pad', document.getElementById('pad').checked ? 'true' : 'false');

	const res = await fetch('/api/resize', {
		method: 'POST',
		body: data
	});
	if (!res.ok) {
		const txt = await res.text();
		preview.innerHTML = `<div class="preview-card">Error: ${txt}</div>`;
		return;
	}
	const blob = await res.blob();
	const url = URL.createObjectURL(blob);
	const img = document.createElement('img');
	img.src = url;
	const card = document.createElement('div');
	card.className = 'preview-card';
	const link = document.createElement('a');
	const disp = res.headers.get('Content-Disposition') || 'attachment; filename="resized"';
	const match = disp.match(/filename="?([^";]+)"?/);
	const filename = match ? match[1] : 'resized';
	link.href = url;
	link.download = filename;
	link.textContent = 'Download resized image';
	const meta = document.createElement('div');
	meta.className = 'meta';
	meta.textContent = `${blob.type} • ${(blob.size/1024).toFixed(1)} KB`;
	card.appendChild(img);
	card.appendChild(link);
	card.appendChild(meta);
	preview.appendChild(card);
});
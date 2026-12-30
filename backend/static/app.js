(() => {
  const tokenInput = document.querySelector('#token');
  const promptInput = document.querySelector('#prompt');
  const generateButton = document.querySelector('#generate');
  const message = document.querySelector('#message');
  const jobId = document.querySelector('#job-id');
  const jobStatus = document.querySelector('#job-status');
  let bearerToken = '';

  tokenInput.addEventListener('input', () => { bearerToken = tokenInput.value.trim(); });
  generateButton.addEventListener('click', async () => {
    bearerToken = tokenInput.value.trim();
    const prompt = promptInput.value.trim();
    if (!bearerToken) { message.textContent = 'Enter a synthetic demo token.'; return; }
    if (prompt.length < 5 || prompt.length > 2000) { message.textContent = 'Prompt must be 5–2000 characters.'; return; }

    generateButton.disabled = true;
    message.textContent = 'Submitting job…';
    jobStatus.textContent = 'queued';
    try {
      const response = await fetch(`${window.location.origin}/api/generate`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${bearerToken}`,
          'Idempotency-Key': crypto.randomUUID()
        },
        body: JSON.stringify({ prompt })
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || `HTTP ${response.status}`);
      jobId.textContent = `Job ID: ${payload.job_id}`;
      jobStatus.textContent = payload.status;
      message.textContent = 'Job accepted. Polling status…';

      for (let i = 0; i < 90; i++) {
        await new Promise(resolve => setTimeout(resolve, 2000));
        const statusResponse = await fetch(`${window.location.origin}/api/jobs/${encodeURIComponent(payload.job_id)}`, {
          headers: { 'Authorization': `Bearer ${bearerToken}` }
        });
        const current = await statusResponse.json();
        if (!statusResponse.ok) throw new Error(current.detail || `HTTP ${statusResponse.status}`);
        jobStatus.textContent = current.status;
        if (current.status === 'succeeded' || current.status === 'failed') {
          message.textContent = current.status === 'succeeded'
            ? 'Generation completed successfully.'
            : `Generation failed: ${current.error_code || 'unknown error'}`;
          break;
        }
      }
    } catch (error) {
      message.textContent = `Request failed: ${error.message}`;
    } finally {
      generateButton.disabled = false;
    }
  });
})();

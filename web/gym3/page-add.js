(function(){
  // SPA Shell integration
  (function(){
    const p = document.getElementById('page') || document.querySelector('#page>div') || document.body;
    if(!p) return;

    // Security: Ensure login check is active (assumed Shell wrapper handles this before load, 
    // but verifying user session state)
    if(!window.SPXSEC || !SPXSEC.requireLogin()) return;

    // Utility: Escape text for DOM safety
    const esc = SPXSEC.esc || String;

    // 1. Data: Fetch Plans
    const plans = SPX.list('plans') || [];
    
    // Helper to get dropdown option
    const getPlanOpts = () => plans.length ? plans.map(p => '<option value="'+esc(p.id)+'">'+esc(p.name)+'</option>').join('') : '<option value="" disabled selected>No plans yet - add one below</option>';

    // 2. Build HTML
    const template = `
      <div class="card p-2">
        <div class="row mb-2"><h2>Register Member</h2></div>
        <form id="addMemberForm">
          <div class="row mb-2">
            <label>Name:</label>
            <input type="text" id="nameField" class="input" required /><span class="error" id="nameError"></span>
          </div>
          <div class="row mb-2">
            <label>Phone:</label>
            <input type="tel" id="phoneField" class="input" required /><span class="error" id="phoneError"></span>
          </div>
          <div class="row mb-2">
            <label>Plan:</label>
            <select id="planField" class="input">${getPlanOpts()}</select>
            <span class="error planError" id="planError"></span>
          </div>
          <div class="row mb-2">
            <label>Start Date:</label>
            <input type="date" id="dateField" class="input" required /><span class="error" id="dateError"></span>
          </div>
          <div class="row mb-2">
            <div id="PhotoArea" style="display:none; text-align:center; margin: 8px 0;">
              <video id="camPreview" style="width:100%; height:160px; object-fit:cover; background:#222;" muted autoplay></video>
              <div style="margin-top:5px; display:flex; gap:5px; justify-content:center;">
                <button type="button" id="btnCapture" class="btn primary">Take Photo</button>
              </div>
            </div>
            <label>Face Photo (<span style="font-size:0.85em; color:#666">(Optional)</span>):</label>
            <button type="button" class="btn secondary" id="btnOpenCam" style="padding: 6px 12px; font-size:13px;">Camera</button>
          </div>
          <div class="row mb-2">
            <label class="checkbox-label">I accept the terms and conditions</label>
            <input type="checkbox" id="consentField" required />
            <span class="error" id="consentError"></span>
          </div>
          
          <!-- Layout: Reset canvas between photos -->
          <canvas id="photoCanvas" style="display:none;"></canvas>

          <input type="hidden" id="photoField" />

          <div class="row mt-2">
            <button type="submit" class="btn primary btn-block" style="width:100%">Register Member</button>
          </div>
        </form>
      </div>
    `;
    
    // Inject form into SPA
    if(!p.querySelector('#addMemberForm')) {
      p.insertAdjacentHTML('beforeend', template);
    }

    // 3. Event: Open Camera
    const video = document.getElementById('camPreview');
    const canvas = document.getElementById('photoCanvas');
    const ctx = canvas.getContext('2d');
    const btnOpenCam = document.getElementById('btnOpenCam');
    const btnCapture = document.getElementById('btnCapture');

    btnOpenCam.addEventListener('click', () => {
      video.srcObject = null; // Stop previous streams
      btnOpenCam.style.display = 'none';
      
      btnOpenCam.addEventListener('click', () => {
        navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user' } })
          .then(stream => {
            video.srcObject = stream;
            btnOpenCam.style.display = 'inline-block';
          })
          .catch(err => alert('Camera access denied. Please enable permissions.'));
      });
    }, { once: true });

    // 4. Event: Capture Photo
    btnCapture.addEventListener('click', () => {
      video.play();
      btnCapture.disabled = true;
      btnCapture.textContent = 'Processing...';
      
      setTimeout(() => {
        try {
           // Ensure video ready
           if(video.readyState === video.HAVE_ENOUGH_DATA || video.readyState === video.HAVE_CURRENT_DATA) {
             canvas.width = video.videoWidth || 200;
             canvas.height = video.videoHeight || 200;
             
             // Draw and Convert
             ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
             const dataUrl = canvas.toDataURL('image/jpeg', 0.7);
             video.pause();
             
             document.getElementById('photoField').value = dataUrl;
             document.getElementById('PhotoArea').style.display = 'none';
             video.srcObject = null; // Cleanup
             
             btnOpenCam.style.display = 'inline-block';
             btnOpenCam.textContent = 'Retake';
             btnCapture.textContent = 'Take Photo';
             btnCapture.disabled = false;
             
             // Reset Video
             const stream = video.srcObject;
             if(stream) stream.getTracks().forEach(track => track.stop());
           }
        } catch(e) {
          console.error('Error capturing frame:', e);
          alert('Could not capture image. Ensure camera permissions are active.');
        }
      }, 300);
    });

    // 5. Event: Form Submit
    const form = document.getElementById('addMemberForm');
    const canvasArea = document.getElementById('PhotoArea');
    
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      
      // 1. Sanitize/Catch Errors
      const readName = () => {
         let el = document.getElementById('nameField');
         if(!el) throw new Error('Name field missing');
         let val = el.value.trim();
         if(val.length < 2) throw new Error("Name too short");
         if(!/[a-zA-Z]/.test(val)) throw new Error("Invalid chars in name");
         return val;
      };

      // 2. Data Gathering
      const name = readName();
      const phone = document.getElementById('phoneField').value;
      const planCode = document.getElementById('planField').value;
      const date = document.getElementById('dateField').value;
      const consent = document.getElementById('consentField').checked;
      
      // Convert Image URL
      let photo = document.getElementById('photoField').value;
      
      // 3. Add Member Record
      const newId = SPX.uid();
      
      // SPX.add structure
      const memberData = {
        id: newId,
        name: name,
        phone: phone,
        plan: planCode,
        planId: planCode,
        joined: date,
        expires: (function(){var pl=SPX.find('plans',planCode);var d=new Date(date);d.setDate(d.getDate()+(pl?pl.days:30));return d.toISOString().slice(0,10);})(),
        start: date,
        photo: photo, // Data URL string
        consent: consent,
        status: 'active',
        created: Date.now()
      };
      
      // Assuming SPX.add is the main entry point for collections
      // In a typical SPA, might require finding the collection by strict match
      // Assuming structure: SPX.add(tags, data)
      // If collection missing, we create it
      
      try {
         // 1. Save Member
         // Note: SPX.list('plans') handles the fallback, so we assume list/add are robust wrappers
         SPX.add('members', memberData);
         
         // 2. Send Draft Message
         // Construct message safely, avoiding polyfills like fetch which might be missing
         const msg = `New member registered for ${(SPX.find('plans',planCode)||{}).name||planCode}.`;
         
         // Using SPX.add to create a draft record
         // We pass the status explicitly
         SPX.add('drafts', {
             id: SPX.uid(),
             memberId: newId,
             to: phone,
             type: 'welcome',
             text: msg,
             status: 'draft', // Not sent yet
             created: Date.now()
         });
         
         alert('Member registered successfully! Draft saved.');
         location.reload(); // Refresh app
         
      } catch(err) {
         alert('Error: ' + err.message);
      }
    });
  })();
  

  /* quick plan creator (sandbox glue) */
  try{var pg=document.getElementById('page');var box=document.createElement('div');box.className='card';box.style.marginTop='12px';
  box.innerHTML='<h3>Add plan</h3><input id="qpName" class="input" aria-label="Plan name" placeholder="Plan name"> <input id="qpDays" class="input" type="number" aria-label="Days" placeholder="Days"> <input id="qpPrice" class="input" type="number" aria-label="Price" placeholder="Price"> <button type="button" class="btn" id="qpGo">Save plan</button><p id="qpMsg" style="font-size:13px"></p>';
  pg.appendChild(box);document.getElementById('qpGo').onclick=function(){var n=document.getElementById('qpName').value.trim(),d=+document.getElementById('qpDays').value,p=+document.getElementById('qpPrice').value;if(!n||d<=0||p<0||isNaN(p)){document.getElementById('qpMsg').textContent='Enter name, days and price.';return}try{SPX.add('plans',{id:SPX.uid(),name:n,days:d,price:p});location.reload()}catch(e){document.getElementById('qpMsg').textContent=e.message}}}catch(e){}
})();

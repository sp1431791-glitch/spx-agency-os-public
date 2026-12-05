(function(){
  if(!window.SPXSEC||!SPXSEC.requireLogin())return;

  const page = document.getElementById('page');
  const ownerId = SPX.uid();

  // Member list
  const membersList = document.createElement('div');
  membersList.className = 'card grid';
  membersList.innerHTML = '<h3>Members</h3><div id="members"></div>';

  // Chat container
  const chatContainer = document.createElement('div');
  chatContainer.className = 'card';
  chatContainer.innerHTML = `
    <div id="messages"></div>
    <div class="row">
      <input type="text" id="messageInput" class="input" aria-label="Type your message" placeholder="Type your message">
      <button id="sendButton" class="btn">Send</button>
    </div>
    <p style="font-size:12px;color:#666">Local notes only, nothing is sent to members.</p>
  `;

  // Local storage key
  const getStorageKey = (memberId) => `spx_chat_${memberId}`;

  // Load members
  const loadMembers = () => {
    const members = SPX.list('members') || [];
    const membersDiv = document.getElementById('members');
    membersDiv.innerHTML = members.length ? members.map(member =>
      `<div class="card" role="button" tabindex="0" onkeydown="if(event.key==='Enter'||event.key===' '){event.preventDefault();this.click()}" onclick="loadChat('${member.id}')">
        <h4>${SPX.esc(member.name)}</h4>
      </div>`
    ).join('') : '<p>No members found</p>';
  };

  // Load chat messages
  const loadChat = (memberId) => {
    const messages = JSON.parse(localStorage.getItem(getStorageKey(memberId))) || [];
    const messagesDiv = document.getElementById('messages');
    messagesDiv.innerHTML = messages.length ? messages.map(msg =>
      `<div style="margin:8px 0;${msg.from === ownerId ? 'text-align:right' : ''}">
        <span style="font-size:12px;color:#999">${new Date(msg.t).toLocaleTimeString()}</span>
        <div style="padding:8px 12px;background:#222;border-radius:12px;max-width:80%;inline-block">
          ${SPX.esc(msg.text)}
        </div>
      </div>`
    ).join('') : '<p>No messages yet</p>';

    // Set active member
    document.getElementById('activeMember').value = memberId;
  };

  // Send message
  const sendMessage = () => {
    const memberId = document.getElementById('activeMember').value;
    const input = document.getElementById('messageInput');
    const text = input.value.trim();

    if (!text || !memberId) return;

    const messages = JSON.parse(localStorage.getItem(getStorageKey(memberId))) || [];
    messages.push({
      t: Date.now(),
      text,
      from: ownerId
    });
    localStorage.setItem(getStorageKey(memberId), JSON.stringify(messages));

    input.value = '';
    loadChat(memberId);
  };

  // Initialize
  page.innerHTML = '';
  page.appendChild(membersList);
  page.appendChild(chatContainer);

  // Event listeners
  document.getElementById('sendButton').addEventListener('click', sendMessage);
  document.getElementById('messageInput').addEventListener('keypress', (e) => {
    if (e.key === 'Enter') sendMessage();
  });

  // Hidden field for active member
  const activeMember = document.createElement('input');
  activeMember.type = 'hidden';
  activeMember.id = 'activeMember';
  page.appendChild(activeMember);

  // Load initial data
  loadMembers();
})();

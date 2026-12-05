/**
 * spx-nav.js
 * ------------
 * Dynamically injects the navigation UI for SPX GYM OS into <div id="nav-root">.
 *
 * Features:
 *  • Desktop left‑hand sidebar with logo, menu and Logout button.
 *  • Mobile top bar, bottom tab bar and slide‑in side menu.
 *  • Automatic “active” menu item based on current URL.
 *  • Calls SPXSEC.touch() on any interactive element to keep the session alive.
 *  • Calls SPXSEC.logout() when Logout is clicked.
 *
 * Assumptions:
 *  • A <div id="nav-root"></div> exists in the document.
 *  • CSS provides the required classes:
 *        .desktop, .mobile, .sidebar, .topbar, .bottom‑tabs,
 *        .active, .menu‑toggle, .overlay, .open, … etc.
 *  • Icons are supplied via inline SVGs (see below).
 *
 * No external libraries are used; all UI creation is pure JavaScript.
 **/;(function(){
    const navRoot=document.getElementById('nav-root');
    if(!navRoot){console.warn('spx-nav: missing #nav-root');return;}
    /* Basic icon SVG helpers */
    const icons={
        dumbbell:`<svg viewBox="0 0 24 24" fill="currentColor"><path d="M3 12h3V9h2v3h4V9h2v3h3v2h-3v3h-2v-3h-4v3h-2v-3H6v-2z"/></svg>`,
        home:`<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 3L2 12h3v9h4v-6h4v6h4v-9h3z"/></svg>`,
        users:`<svg viewBox="0 0 24 24" fill="currentColor"><path d="M16 11c1.7 0 3 1.3 3 3v5h-6v-5c0-1.7 1.3-3 3-3zm-8 0c1.7 0 3 1.3 3 3v5H6v-5c0-1.7 1.3-3 3-3zm4-7c-2.2 0-4 1.8-4 4s1.8 4 4 4 4-1.8 4-4-1.8-4-4-4z"/></svg>`,
        calendar:`<svg viewBox="0 0 24 24" fill="currentColor"><path d="M7 10v5h5v-5h-5zm9-1h-4V6h4v3zM5 3v2h14V3h-14zm0 18h14v-2H5v2zm0-10h2v2H5v-2z"/></svg>`,
        chat:`<svg viewBox="0 0 24 24" fill="currentColor"><path d="M21 6h-18c-1.1 0-2 .9-2 2v8c0 1.1.9 2 2 2h5v4l5-4h9c1.1 0 2-.9 2-2V8c0-1.1-.9-2-2-2z"/></svg>`,
        settings:`<svg viewBox="0 0 24 24" fill="currentColor"><path d="M19.4 12.94l1.73-1.27c.1-.07.1-.21 0-.29l-1.8-2.54c-.09-.13-.26-.14-.39-.04l-2.05 1.3c-.52-.4-1.08-.73-1.68-.97l-.3-2.42c0-.18-.14-.32-.32-.32h-2.81c-.18 0-.32.14-.32.32l-.3 2.42c-.6.24-1.16.57-1.68.97l-2.05-1.3c-.13-.1-.3-.09-.39.04l-1.8 2.54c-.1.07-.1.21 0 .29l1.73 1.27c-.2.65-.3 1.33-.3 2.02s.1 1.37.3 2.02l-1.73 1.27c-.1.07-.1.21 0 .29l1.8 2.54c.09.13.26.14.39.04l2.05-1.3c.52.4 1.08.73 1.68.97l.3 2.42c0 .18.14.32.32.32h2.81c.18 0 .32-.14.32-.32l.3-2.42c.6-.24 1.16-.57 1.68-.97l2.05 1.3c.13.1.3.09.39-.04l1.8-2.54c.1-.07.1-.21 0-.29l-1.73-1.27c.2-.65.3-1.33.3-2.02s-.1-1.37-.3-2.02zM12 15.5c-1.93 0-3.5-1.57-3.5-3.5s1.57-3.5 3.5-3.5 3.5 1.57 3.5 3.5-1.57 3.5-3.5 3.5z"/></svg>`,
        more:`<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 4c-1.1 0-2 .9-2 2 0 .84.54 1.55 1.32 1.8.84.25 1.68.75 2.21 1.7.02-.26.05-.51.08-.77C13.76 9.23 14 9 14 8.5c0-.55-.45-1-1-1h-1z"/></svg>`
    };

    /* Create DOM nodes */
    const createMenuItem=(label, href)=> {
        const li=document.createElement('li');
        const a=document.createElement('a');
        a.href=href;
        a.innerHTML=label;
        a.addEventListener('click',()=>{SPXSEC.touch();});
        li.appendChild(a);
        return li;
    };

    /* Determine active path */
    const currentHref=new URL(window.location.href).pathname;
    const isActive=(href)=> currentHref.endsWith(href);

    /* Sidebar for desktop */
    const sidebar=document.createElement('nav');
    sidebar.className='sidebar desktop';
    sidebar.innerHTML=`
        <div class="logo">
            ${icons.dumbbell}
            <span class="brand">SPX GYM OS</span>
            <small class="subtitle">Train. Track. Grow.</small>
        </div>
        <ul class="menu">
            ${createMenuItem(`${icons.home}<span>Dashboard</span>`, 'gym.html').outerHTML}
            ${createMenuItem(`${icons.users}<span>Members</span>`, 'gym_members.html').outerHTML}
            ${createMenuItem(`${icons.calendar}<span>Attendance</span>`, 'gym_ops.html').outerHTML}
            ${createMenuItem(`${icons.chat}<span>Chat</span>`, 'gym_chat.html').outerHTML}
            ${createMenuItem(`${icons.settings}<span>Revenue</span>`, 'gym_ops.html#payments').outerHTML}
            ${createMenuItem(`${icons.more}<span>WhatsApp & AI Agent</span>`, 'gym_wa.html').outerHTML}
            ${createMenuItem(`${icons.settings}<span>Settings</span>`, 'gym_wa.html#settings').outerHTML}
            ${createMenuItem(`${icons.settings}<span>Privacy</span>`, 'privacy.html').outerHTML}
            <li><button class="logout-btn" id="desktop-logout">Logout</button></li>
        </ul>
    `;
    /* Active class */
    Array.from(sidebar.querySelectorAll('a')).forEach(a=>{
        if(isActive(a.getAttribute('href'))){ a.classList.add('active'); }
    });

    /* Mobile header */
    const mobileHeader=document.createElement('div');
    mobileHeader.className='topbar';
    mobileHeader.innerHTML=`
        <div class="header-left">
            <span class="title">SPX GYM OS</span>
            <span class="status-chip"></span>
        </div>
        <div class="header-right">
            <span class="avatar"></span>
            <button class="menu-toggle" id="mobile-menu-toggle">☰</button>
        </div>
    `;
    mobileHeader.querySelector('.menu-toggle').addEventListener('click',()=>{navRoot.classList.toggle('open');});

    /* Mobile side menu (same items + logout) */
    const mobileSidebar=document.createElement('nav');
    mobileSidebar.className='sidebar mobile';
    mobileSidebar.innerHTML=`
        <div class="logo">
            ${icons.dumbbell}
            <span class="brand">SPX GYM OS</span>
            <small class="subtitle">Train. Track. Grow.</small>
        </div>
        <ul class="menu">
            ${createMenuItem(`${icons.home}<span>Dashboard</span>`, 'gym.html').outerHTML}
            ${createMenuItem(`${icons.users}<span>Members</span>`, 'gym_members.html').outerHTML}
            ${createMenuItem(`${icons.calendar}<span>Attendance</span>`, 'gym_ops.html').outerHTML}
            ${createMenuItem(`${icons.chat}<span>Chat</span>`, 'gym_chat.html').outerHTML}
            ${createMenuItem(`${icons.settings}<span>Revenue</span>`, 'gym_ops.html#payments').outerHTML}
            ${createMenuItem(`${icons.more}<span>WhatsApp & AI Agent</span>`, 'gym_wa.html').outerHTML}
            ${createMenuItem(`${icons.settings}<span>Settings</span>`, 'gym_wa.html#settings').outerHTML}
            ${createMenuItem(`${icons.settings}<span>Privacy</span>`, 'privacy.html').outerHTML}
        </ul>
        <button class="logout-btn" id="mobile-logout">Logout</button>
    `;
    Array.from(mobileSidebar.querySelectorAll('a')).forEach(a=>{
        if(isActive(a.getAttribute('href'))){ a.classList.add('active'); }
    });

    /* Mobile bottom tabs */
    const bottomTabs=document.createElement('div');
    bottomTabs.className='bottom-tabs';
    bottomTabs.innerHTML=`
        <a href="gym.html" class="${isActive('gym.html')?'active':''}">${icons.home}<span>Home</span></a>
        <a href="gym_members.html" class="${isActive('gym_members.html')?'active':''}">${icons.users}<span>Members</span></a>
        <a href="gym_ops.html" class="${isActive('gym_ops.html')?'active':''}">${icons.calendar}<span>Attendance</span></a>
        <a href="gym_chat.html" class="${isActive('gym_chat.html')?'active':''}">${icons.chat}<span>Chat</span></a>
        <a href="#" class="more-btn">${icons.more}<span>More</span></a>
    `;
    bottomTabs.querySelector('.more-btn').addEventListener('click',e=>{
        e.preventDefault();
        navRoot.classList.toggle('open');
    });

    /* Logout button logic */
    document.getElementById('desktop-logout')?.addEventListener('click',e=>{
        e.preventDefault();
        SPXSEC.logout();
    });
    document.getElementById('mobile-logout')?.addEventListener('click',e=>{
        e.preventDefault();
        SPXSEC.logout();
    });

    /* Append everything to nav-root */
    navRoot.appendChild(sidebar);
    navRoot.appendChild(mobileHeader);
    navRoot.appendChild(mobileSidebar);
    navRoot.appendChild(bottomTabs);

    /* Ensure session stays alive on any nav click */
    navRoot.addEventListener('click',e=>{
        if(e.target.closest('a, button')){ SPXSEC.touch(); }
    });
})();

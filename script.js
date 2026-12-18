(function(){
  const CATEGORIES = [
    {id:'dashboard', label:'Dashboard', icon:'📊'},
    {id:'Official Prelims PYQs', label:'Official Prelims PYQs', icon:'📘'},
    {id:'Official Mains PYQs', label:'Official Mains PYQs', icon:'📗'},
    {id:'Subject-wise Question Banks', label:'Subject-wise Question Banks', icon:'📚'},
    {id:'Practice Questions', label:'Practice Questions', icon:'✏️'},
    {id:'AI Prediction Questions', label:'AI Prediction Questions', icon:'🤖'},
    {id:'Mock Tests', label:'Mock Tests', icon:'📝'},
    {id:'Answer Keys and Solutions', label:'Answer Keys and Solutions', icon:'🔑'},
    {id:'Bihar Special', label:'Bihar Special', icon:'🏛️'},
    {id:'Current Affairs', label:'Current Affairs', icon:'📰'},
    {id:'Revision Notes', label:'Revision Notes', icon:'🔄'},
    {id:'Mains Answer Writing', label:'Mains Answer Writing', icon:'✍️'},
    {id:'Essay Preparation', label:'Essay Preparation', icon:'📄'},
    {id:'Syllabus', label:'Syllabus', icon:'📋'},
    {id:'Study Roadmap – 90 Days', label:'Study Roadmap – 90 Days', icon:'🗺️'},
    {id:'Daily Study Trackers', label:'Daily Study Trackers', icon:'📅'},
    {id:'Performance Reports', label:'Performance Reports', icon:'📈'},
    {id:'Excel Trackers', label:'Excel Trackers', icon:'📊'},
    {id:'Quality and Audit Reports', label:'Quality and Audit Reports', icon:'🔍'},
    {id:'Backups and ZIP Packages', label:'Backups and ZIP Packages', icon:'🗜️'},
    {id:'All Files', label:'All Files', icon:'📁'},
  ];

  const inv = (window.BPSC_INVENTORY || []).slice();
  const state = {
    category: 'dashboard',
    search: '',
    type: 'all',
    sort: 'name-asc',
    page: 1,
    pageSize: 50,
  };

  function fmtSize(b){
    if(b < 1024) return b + ' B';
    if(b < 1024*1024) return (b/1024).toFixed(1) + ' KB';
    return (b/(1024*1024)).toFixed(1) + ' MB';
  }
  function esc(s){ return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }

  function countCat(id){
    if(id === 'All Files' || id === 'dashboard') return inv.length;
    return inv.filter(f=>f.category===id).length;
  }

  function buildNav(){
    const nav = document.getElementById('nav');
    nav.innerHTML = CATEGORIES.map(c=>{
      const cnt = countCat(c.id);
      return `<a class="nav-item${state.category===c.id?' active':''}" data-cat="${esc(c.id)}">
        <span>${c.icon} ${esc(c.label)}</span>
        <span class="count">${cnt}</span>
      </a>`;
    }).join('');
    nav.querySelectorAll('.nav-item').forEach(a=>{
      a.addEventListener('click', ()=>{
        state.category = a.dataset.cat;
        state.page = 1;
        buildNav();
        render();
        closeSidebar();
      });
    });
  }

  function buildTypeFilter(){
    const sel = document.getElementById('typeFilter');
    const types = [...new Set(inv.map(f=>f.type))].sort();
    types.forEach(t=>{
      const o = document.createElement('option');
      o.value = t; o.textContent = t;
      sel.appendChild(o);
    });
  }

  // Dashboard cards
  function renderDashboard(){
    const dash = document.getElementById('dashboardView');
    if(state.category !== 'dashboard'){ dash.innerHTML=''; return; }
    const total = inv.length;
    const pdfs = inv.filter(f=>f.type==='PDF').length;
    const excelCsv = inv.filter(f=>f.type==='Excel'||f.type==='CSV').length;
    const mocks = inv.filter(f=>f.category==='Mock Tests').length;
    const pyq = inv.filter(f=>f.category==='Official Prelims PYQs'||f.category==='Official Mains PYQs').length;
    const notes = inv.filter(f=>f.category==='Revision Notes').length;
    const practice = inv.filter(f=>f.category==='Practice Questions').length;
    const zips = inv.filter(f=>f.type==='ZIP').length;
    const subjects = inv.filter(f=>f.category==='Subject-wise Question Banks').length;
    const bihar = inv.filter(f=>f.category==='Bihar Special').length;
    const ai = inv.filter(f=>f.category==='AI Prediction Questions').length;

    const cards = [
      {label:'Total files', value:total, sub:'All scanned files'},
      {label:'PDF files', value:pdfs, sub:'Portable documents'},
      {label:'Excel/CSV files', value:excelCsv, sub:'Spreadsheets and data'},
      {label:'Mock tests', value:mocks, sub:'Question papers and keys'},
      {label:'PYQ files', value:pyq, sub:'Official prelims and mains'},
      {label:'Revision notes', value:notes, sub:'Notes and revision books'},
      {label:'Practice question files', value:practice, sub:'Practice banks'},
      {label:'ZIP packages', value:zips, sub:'Archives'},
      {label:'Subject-wise banks', value:subjects, sub:'Subject question banks'},
      {label:'Bihar Special', value:bihar, sub:'Bihar special files'},
      {label:'AI prediction files', value:ai, sub:'AI-generated predictions'},
    ];
    dash.innerHTML = `<div class="dashboard">${cards.map(c=>`
      <div class="card"><div class="label">${esc(c.label)}</div><div class="value">${c.value}</div><div class="sub">${esc(c.sub)}</div></div>
    `).join('')}</div>
    <div class="folders">
      <h3>Browse top-level folders</h3>
      <div class="folder-grid" id="folderGrid"></div>
    </div>`;
    // folders
    const folders = [...new Set(inv.map(f=>f.path.split('/')[0]))].sort();
    const grid = document.getElementById('folderGrid');
    grid.innerHTML = folders.map(fd=>{
      const cnt = inv.filter(f=>f.path.split('/')[0]===fd).length;
      return `<a class="folder-link" href="#" data-folder="${esc(fd)}">${esc(fd)} <span style="color:var(--muted)">(${cnt})</span></a>`;
    }).join('');
    grid.querySelectorAll('.folder-link').forEach(a=>{
      a.addEventListener('click', (e)=>{
        e.preventDefault();
        state.category = 'All Files';
        state.search = a.dataset.folder + '/';
        document.getElementById('search').value = state.search;
        state.page = 1;
        buildNav();
        render();
      });
    });
  }

  function filtered(){
    let list = inv.slice();
    // category
    if(state.category !== 'dashboard' && state.category !== 'All Files'){
      list = list.filter(f=>f.category === state.category);
    }
    // search
    const q = state.search.trim().toLowerCase();
    if(q){
      const tokens = q.split(/\s+/).filter(Boolean);
      const norm = (s) => s.toLowerCase().replace(/[_-]/g,' ');
      list = list.filter(f=>{
        const hay = norm(f.name + ' ' + f.path);
        return tokens.every(t => hay.includes(t));
      });
    }
    // type
    if(state.type !== 'all'){
      list = list.filter(f=>f.type === state.type);
    }
    // sort
    list.sort((a,b)=>{
      switch(state.sort){
        case 'name-asc': return a.name.localeCompare(b.name);
        case 'name-desc': return b.name.localeCompare(a.name);
        case 'path-asc': return a.path.localeCompare(b.path);
        case 'size-desc': return b.size - a.size;
        case 'size-asc': return a.size - b.size;
      }
      return 0;
    });
    return list;
  }

  function canOpen(f){
    return ['PDF','Text/Markdown','CSV','Image','Script','Data/Script'].includes(f.type);
  }

  function actionsHtml(f){
    const openBtn = canOpen(f) ? `<a class="btn btn-open" href="${esc(f.path)}" target="_blank" rel="noopener">Open</a>` : '';
    const dlBtn = `<a class="btn" href="${esc(f.path)}" download>Download</a>`;
    let extra = '';
    if(f.category === 'AI Prediction Questions'){
      extra = `<span class="badge badge-ai">AI prediction</span>`;
    }
    return openBtn + dlBtn + extra;
  }

  function renderTable(){
    const viewTitle = document.getElementById('viewTitle');
    const filesView = document.getElementById('filesView');
    const dashboardView = document.getElementById('dashboardView');
    const searching = state.search.trim() !== '';
    if(state.category === 'dashboard' && !searching){
      filesView.style.display = 'none';
      dashboardView.style.display = 'block';
      renderDashboard();
      return;
    }
    filesView.style.display = 'block';
    dashboardView.style.display = 'none';
    const cat = CATEGORIES.find(c=>c.id===state.category);
    if(searching && state.category === 'dashboard'){
      viewTitle.textContent = 'Search results';
    } else {
      viewTitle.textContent = cat ? cat.label : state.category;
    }

    const list = filtered();
    const total = list.length;
    const pages = Math.max(1, Math.ceil(total / state.pageSize));
    if(state.page > pages) state.page = pages;
    const start = (state.page-1)*state.pageSize;
    const pageItems = list.slice(start, start+state.pageSize);

    document.getElementById('resultCount').textContent = total + ' files';

    const tbody = document.getElementById('fileBody');
    tbody.innerHTML = pageItems.map(f=>`
      <tr>
        <td class="name">${esc(f.name)}</td>
        <td class="path">${esc(f.path)}</td>
        <td class="type">${esc(f.type)}</td>
        <td class="size">${fmtSize(f.size)}</td>
        <td class="actions">${actionsHtml(f)}</td>
      </tr>
    `).join('');

    const empty = document.getElementById('emptyMsg');
    empty.style.display = total === 0 ? 'block' : 'none';

    // pagination
    const pag = document.getElementById('pagination');
    if(pages <= 1){ pag.innerHTML=''; return; }
    let html = '';
    html += `<button ${state.page===1?'disabled':''} data-p="${state.page-1}">Prev</button>`;
    // show a window of pages
    const win = 5;
    let s = Math.max(1, state.page - 2);
    let e = Math.min(pages, s + win - 1);
    if(e - s < win - 1) s = Math.max(1, e - win + 1);
    for(let i=s;i<=e;i++){
      html += `<button class="${i===state.page?'active':''}" data-p="${i}">${i}</button>`;
    }
    html += `<button ${state.page===pages?'disabled':''} data-p="${state.page+1}">Next</button>`;
    pag.innerHTML = html;
    pag.querySelectorAll('button').forEach(b=>{
      b.addEventListener('click', ()=>{
        const p = parseInt(b.dataset.p);
        if(!isNaN(p)){ state.page = p; renderTable(); }
      });
    });
  }

  function render(){
    renderTable();
  }

  // sidebar mobile
  function closeSidebar(){
    document.getElementById('sidebar').classList.remove('open');
  }
  document.getElementById('menuBtn').addEventListener('click', ()=>{
    document.getElementById('sidebar').classList.toggle('open');
  });

  // search
  const searchInput = document.getElementById('search');
  searchInput.addEventListener('input', ()=>{
    state.search = searchInput.value;
    state.page = 1;
    render();
  });
  document.getElementById('typeFilter').addEventListener('change', (e)=>{
    state.type = e.target.value;
    state.page = 1;
    render();
  });
  document.getElementById('sortSelect').addEventListener('change', (e)=>{
    state.sort = e.target.value;
    state.page = 1;
    render();
  });

  buildTypeFilter();
  buildNav();
  render();
})();

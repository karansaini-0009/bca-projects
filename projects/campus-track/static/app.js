const content = document.getElementById('app-content');
const title = document.getElementById('page-title');
const dialog = document.getElementById('student-dialog');
const studentForm = document.getElementById('student-form');
const toastRegion = document.getElementById('toast-region');
const now = new Date();
const today = [now.getFullYear(), String(now.getMonth() + 1).padStart(2, '0'), String(now.getDate()).padStart(2, '0')].join('-');

const esc = (value) => String(value ?? '').replace(/[&<>"']/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const api = async (url, options = {}) => {
  const response = await fetch(url, {headers:{'Content-Type':'application/json', ...(options.headers || {})}, ...options});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Request failed.');
  return data;
};
function toast(message, type = 'success') {
  toastRegion.innerHTML = '<div class="toast '+type+'">'+esc(message)+'</div>';
  setTimeout(() => { toastRegion.innerHTML = ''; }, 3500);
}
function shellIntro(heading, text, action) {
  return '<section class="welcome-row"><div><h2>'+heading+'</h2><p class="muted">'+text+'</p></div>'+(action || '')+'</section>';
}
function empty(icon, heading, text) {
  return '<div class="empty-state"><div class="empty-icon">'+icon+'</div><h3>'+heading+'</h3><p>'+text+'</p></div>';
}
function studentTable(rows, actions = true) {
  if (!rows.length) return empty('♙','No students yet','Add your first student to start building your class directory.');
  const actionHead = actions ? '<th>Actions</th>' : '';
  return '<div class="table-wrap"><table><thead><tr><th>Student</th><th>Roll number</th><th>Course</th><th>Semester</th>'+actionHead+'</tr></thead><tbody>'+
    rows.map((s) => '<tr><td><strong>'+esc(s.name)+'</strong><small class="cell-sub">'+esc(s.email || 'No email added')+'</small></td><td>'+esc(s.roll_no)+'</td><td>'+esc(s.course)+'</td><td><span class="pill">'+esc(s.semester)+'</span></td>'+
    (actions ? '<td><div class="actions"><button class="link-button" data-edit="'+s.id+'">Edit</button><button class="link-danger" data-delete="'+s.id+'">Delete</button></div></td>' : '')+'</tr>').join('')+
    '</tbody></table></div>';
}
function setPage(page) {
  if (!['dashboard','students','attendance','reports'].includes(page)) page = 'dashboard';
  document.querySelectorAll('[data-page]').forEach((link) => link.classList.toggle('active', link.dataset.page === page));
  title.textContent = ({dashboard:'Dashboard',students:'Students',attendance:'Attendance',reports:'Reports'})[page];
  if (location.hash !== '#'+page) history.replaceState(null, '', '#'+page);
  const render = {dashboard:renderDashboard,students:()=>renderStudents(),attendance:()=>renderAttendance(today),reports:()=>renderReports(today,today)};
  render[page]().catch((error) => { content.innerHTML = empty('!','Could not load this page',esc(error.message)); });
}
async function renderDashboard() {
  const data = await api('/api/dashboard');
  content.innerHTML = shellIntro('Your campus at a glance','A simple view of student records and today\'s attendance.','<button class="button primary" data-action="add">＋ Add student</button>')+
    '<section class="stats-grid">'+
    '<article class="stat-card"><div class="stat-icon violet">♙</div><p>Total students</p><strong>'+data.total_students+'</strong><small>Registered student records</small></article>'+
    '<article class="stat-card"><div class="stat-icon green">✓</div><p>Present today</p><strong>'+data.present_today+'</strong><small>'+esc(data.today)+' · Marked present</small></article>'+
    '<article class="stat-card"><div class="stat-icon orange">–</div><p>Absent today</p><strong>'+data.absent_today+'</strong><small>'+esc(data.today)+' · Marked absent</small></article></section>'+
    '<section class="panel"><div class="panel-heading"><div><h2>Recently added students</h2><p class="muted">The latest student records in your database.</p></div><a class="text-link" href="#students" data-go="students">View all →</a></div>'+
    studentTable(data.recent_students || [],false)+'</section>'+
    '<section class="quick-actions"><a class="quick-card" href="#attendance" data-go="attendance"><span class="quick-icon">✓</span><span><strong>Mark attendance</strong><small>Record a class attendance date</small></span><b>→</b></a><a class="quick-card" href="#reports" data-go="reports"><span class="quick-icon">▤</span><span><strong>View reports</strong><small>Review attendance by date</small></span><b>→</b></a></section>';
}
async function renderStudents(search = '') {
  const rows = await api('/api/students?q='+encodeURIComponent(search));
  content.innerHTML = shellIntro('Student directory','Create, find, update and remove student records.','<button class="button primary" data-action="add">＋ Add student</button>')+
    '<section class="panel"><form id="search-form" class="search-form"><label class="sr-only" for="student-search">Search students</label><input id="student-search" type="search" value="'+esc(search)+'" placeholder="Search by name, roll number or course"><button class="button secondary">Search</button>'+
    (search ? '<button type="button" class="text-link" data-action="clear-search">Clear</button>' : '')+'</form>'+studentTable(rows)+'</section>';
}
async function renderAttendance(selectedDate = today) {
  const data = await api('/api/attendance?date='+encodeURIComponent(selectedDate));
  content.innerHTML = shellIntro('Daily attendance','Choose a date and mark each student\'s status.','<a class="button secondary" href="#reports" data-go="reports">View reports →</a>')+
    '<section class="panel"><form id="attendance-date-form" class="date-toolbar"><div class="field compact"><label for="attendance-date">Attendance date</label><input id="attendance-date" type="date" value="'+esc(data.date)+'" required></div><button class="button secondary">Load date</button></form>'+
    (data.students.length ? '<form id="attendance-form"><div class="table-wrap"><table><thead><tr><th>Student</th><th>Roll number</th><th>Course</th><th>Attendance status</th></tr></thead><tbody>'+
    data.students.map((s) => '<tr><td><strong>'+esc(s.name)+'</strong></td><td>'+esc(s.roll_no)+'</td><td>'+esc(s.course)+'</td><td><select class="status-select" name="status_'+s.id+'" aria-label="Attendance for '+esc(s.name)+'"><option value="" '+(!s.status?'selected':'')+'>Not marked</option><option value="Present" '+(s.status==='Present'?'selected':'')+'>Present</option><option value="Absent" '+(s.status==='Absent'?'selected':'')+'>Absent</option></select></td></tr>').join('')+
    '</tbody></table></div><div class="form-actions"><span class="muted">Unmarked students will be removed from saved attendance for this date.</span><button class="button primary">Save attendance</button></div></form>' : empty('✓','No students to mark','Add student records before taking attendance.',''))+
    '</section>';
}
async function renderReports(start = today, end = today) {
  const data = await api('/api/reports?start_date='+encodeURIComponent(start)+'&end_date='+encodeURIComponent(end));
  const summary = data.summary.length ? data.summary.map((r) => '<tr><td><strong>'+esc(r.attendance_date)+'</strong></td><td><span class="status present">'+r.present_count+'</span></td><td><span class="status absent">'+r.absent_count+'</span></td></tr>').join('') :
    '<tr><td class="table-empty" colspan="3">No attendance has been recorded in this date range.</td></tr>';
  const records = data.records.length ? '<div class="table-wrap"><table><thead><tr><th>Date</th><th>Student</th><th>Roll number</th><th>Course</th><th>Status</th></tr></thead><tbody>'+
    data.records.map((r) => '<tr><td>'+esc(r.attendance_date)+'</td><td><strong>'+esc(r.name)+'</strong></td><td>'+esc(r.roll_no)+'</td><td>'+esc(r.course)+'</td><td><span class="status '+r.status.toLowerCase()+'">'+esc(r.status)+'</span></td></tr>').join('')+
    '</tbody></table></div>' : '<p class="muted">No detailed records to display.</p>';
  content.innerHTML = shellIntro('Attendance reports','Review attendance entries for a selected date range.','<a class="button secondary" href="#attendance" data-go="attendance">Mark attendance →</a>')+
    '<section class="panel"><form id="report-filter" class="date-toolbar"><div class="field compact"><label for="report-start">From</label><input id="report-start" type="date" value="'+esc(data.start_date)+'" required></div><div class="field compact"><label for="report-end">To</label><input id="report-end" type="date" value="'+esc(data.end_date)+'" required></div><button class="button secondary">Apply filter</button></form>'+
    '<div class="table-wrap"><table><thead><tr><th>Date</th><th>Present</th><th>Absent</th></tr></thead><tbody>'+summary+'</tbody></table></div></section>'+
    '<section class="panel report-detail"><div class="panel-heading"><div><h2>Attendance details</h2><p class="muted">Individual student entries for this date range.</p></div><span class="pill">'+data.records.length+' records</span></div>'+records+'</section>';
}
function openStudent(student) {
  studentForm.reset();
  document.getElementById('student-id').value = student ? student.id : '';
  document.getElementById('dialog-title').textContent = student ? 'Edit student' : 'Add student';
  document.getElementById('save-student').textContent = student ? 'Update student' : 'Save student';
  ['roll_no','name','email','phone','course','semester'].forEach((field) => { document.getElementById(field).value = student ? (student[field] ?? '') : ''; });
  document.getElementById('form-error').textContent = '';
  dialog.showModal();
}
content.addEventListener('click', async (event) => {
  const go = event.target.closest('[data-go]');
  if (go) { event.preventDefault(); setPage(go.dataset.go); return; }
  const action = event.target.closest('[data-action]')?.dataset.action;
  if (action === 'add') { openStudent(); return; }
  if (action === 'clear-search') { renderStudents(); return; }
  const edit = event.target.closest('[data-edit]');
  if (edit) {
    try {
      const list = await api('/api/students');
      const student = list.find((item) => item.id === Number(edit.dataset.edit));
      if (!student) throw new Error('Student not found. Refresh the page and try again.');
      openStudent(student);
    } catch (error) { toast(error.message, 'error'); }
    return;
  }
  const remove = event.target.closest('[data-delete]');
  if (remove && confirm('Delete this student and their attendance records?')) {
    try { const result = await api('/api/students/'+remove.dataset.delete,{method:'DELETE'}); toast(result.message); renderStudents(); }
    catch (error) { toast(error.message,'error'); }
  }
});
content.addEventListener('submit', async (event) => {
  event.preventDefault();
  try {
    if (event.target.id === 'search-form') { renderStudents(document.getElementById('student-search').value.trim()); return; }
    if (event.target.id === 'attendance-date-form') { renderAttendance(document.getElementById('attendance-date').value); return; }
    if (event.target.id === 'report-filter') { renderReports(document.getElementById('report-start').value,document.getElementById('report-end').value); return; }
    if (event.target.id === 'attendance-form') {
      const records = Array.from(event.target.querySelectorAll('select')).map((s)=>({student_id:Number(s.name.replace('status_','')),status:s.value || null}));
      const result = await api('/api/attendance',{method:'POST',body:JSON.stringify({date:document.getElementById('attendance-date').value,records})});
      toast(result.message+' ('+result.saved+' records)'); renderAttendance(document.getElementById('attendance-date').value);
    }
  } catch (error) { toast(error.message,'error'); }
});
studentForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(studentForm).entries());
  const id = document.getElementById('student-id').value;
  try {
    const result = await api(id ? '/api/students/'+id : '/api/students',{method:id?'PUT':'POST',body:JSON.stringify(payload)});
    dialog.close(); toast(result.message); setPage('students');
  } catch (error) { document.getElementById('form-error').textContent = error.message; }
});
document.getElementById('close-dialog').addEventListener('click',()=>dialog.close());
document.getElementById('cancel-dialog').addEventListener('click',()=>dialog.close());
document.querySelectorAll('[data-page]').forEach((link)=>link.addEventListener('click',(event)=>{event.preventDefault();setPage(link.dataset.page);}));
window.addEventListener('hashchange',()=>setPage(location.hash.slice(1)||'dashboard'));
document.getElementById('today-label').textContent = new Date().toLocaleDateString(undefined,{weekday:'short',month:'short',day:'numeric',year:'numeric'});
setPage(location.hash.slice(1)||'dashboard');

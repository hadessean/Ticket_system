let selectedShow=null, selectedSeat=null, selectedPrice=0;
const $=id=>document.getElementById(id);
async function loadShows(){
  const res=await fetch('/api/shows'); const shows=await res.json();
  $('shows').innerHTML=shows.map((s,i)=>`<article class="show-card" data-id="${s.id}">
    <div class="poster">${['SCI-FI','ADVENTURE','THRILLER'][i%3]}</div><h3>${escapeHtml(s.title)}</h3>
    <p>${escapeHtml(s.venue)} · ${escapeHtml(s.starts_at)}</p><p class="price">₹${s.price} <span class="muted">/ ticket</span></p></article>`).join('');
  document.querySelectorAll('.show-card').forEach(card=>card.addEventListener('click',()=>chooseShow(shows.find(s=>s.id===card.dataset.id),card)));
}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
async function chooseShow(show,card){
  selectedShow=show;selectedSeat=null;selectedPrice=show.price;
  document.querySelectorAll('.show-card').forEach(c=>c.classList.remove('active'));card.classList.add('active');
  $('booking').classList.remove('hidden');$('selected-title').textContent=show.title;$('show-meta').textContent=`${show.venue} · ${show.starts_at}`;
  $('notice').textContent='';updateSummary();
  const res=await fetch(`/api/shows/${show.id}/seats`);const data=await res.json();
  $('seat-map').innerHTML=data.seats.map(x=>`<button class="seat ${x.status==='booked'?'':'available-seat'}" data-seat="${x.seat}" ${x.status==='booked'?'disabled':''}>${x.seat}</button>`).join('');
  document.querySelectorAll('.available-seat').forEach(b=>b.addEventListener('click',()=>{
    selectedSeat=b.dataset.seat;document.querySelectorAll('.seat').forEach(x=>x.classList.remove('selected'));b.classList.add('selected');updateSummary();
  }));
  $('booking').scrollIntoView({behavior:'smooth',block:'start'});
}
function updateSummary(){$('selection').textContent=selectedSeat?`Seat ${selectedSeat} selected`:'No seat selected';$('total').textContent=`₹${selectedSeat?selectedPrice:0}`;$('book-btn').disabled=!(selectedSeat&&$('customer').value.trim());}
$('customer').addEventListener('input',updateSummary);
$('book-btn').addEventListener('click',async()=>{
  const btn=$('book-btn');btn.disabled=true;$('notice').textContent='Confirming your seat…';
  try{
    const res=await fetch('/api/bookings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({show_id:selectedShow.id,seat:selectedSeat,customer:$('customer').value.trim()})});
    const data=await res.json();
    if(!res.ok)throw new Error(data.error||'Booking failed');
    $('notice').textContent=`✓ Booking confirmed! Booking ID: ${data.booking_id}. Enjoy the show!`;
    const card=document.querySelector(`.show-card[data-id="${selectedShow.id}"]`);await chooseShow(selectedShow,card);selectedSeat=null;updateSummary();
  }catch(e){$('notice').textContent=`⚠ ${e.message}`;if(selectedShow){const card=document.querySelector(`.show-card[data-id="${selectedShow.id}"]`);await chooseShow(selectedShow,card);}}
});
loadShows().catch(()=>$('shows').textContent='Unable to load shows. Please refresh.');

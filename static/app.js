async function fetchProducts(){
  const res = await fetch('/api/products');
  const data = await res.json();
  const list = document.getElementById('productList');
  list.innerHTML = '';
  data.forEach(p=>{
    const li = document.createElement('li');
    const meta = document.createElement('div');
    meta.className='meta';
    const img = document.createElement('img');
    img.src = p.image_url || 'https://via.placeholder.com/64';
    const info = document.createElement('div');
    info.innerHTML = `<strong>${p.name}</strong><div>₹${p.price}</div><div>${p.description||''}</div>`;
    meta.appendChild(img);
    meta.appendChild(info);
    const actions = document.createElement('div');
    actions.className='actions';
    const del = document.createElement('button');
    del.textContent='Delete';
    del.onclick = async ()=> {
      await fetch('/api/products/'+p.id, {method:'DELETE'});
      fetchProducts();
    };
    actions.appendChild(del);
    li.appendChild(meta);
    li.appendChild(actions);
    list.appendChild(li);
  });
}

document.getElementById('addForm').addEventListener('submit', async (e)=>{
  e.preventDefault();
  const name = document.getElementById('name').value;
  const price = parseFloat(document.getElementById('price').value);
  const desc = document.getElementById('desc').value;
  const image = document.getElementById('image').value;
  await fetch('/api/products', {
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({name, price, description:desc, image_url:image})
  });
  document.getElementById('addForm').reset();
  fetchProducts();
});

fetchProducts();

```{=html}
<ul>
<% const label = item => item['listing-title'] || (item.jpcc && item.jpcc.name) || item.title;
   const order = item => Number.isFinite(item['listing-order']) ? item['listing-order'] : Number.MAX_SAFE_INTEGER;
   const clubs = items.slice().sort((a, b) => order(a) - order(b) || label(a).localeCompare(label(b)));
   for (const item of clubs) { %>
<li><a href="<%- item.path %>"><%- label(item) %></a></li>
<% } %>
</ul>
```

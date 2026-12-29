---
layout: page
permalink: /publications/
title: publications
description:
nav: true
nav_order: 2
---

<!-- _pages/publications.md -->

{% assign m = site.data.research_metrics %}
{% if m %}
<p class="small text-muted">
  <a href="{{ m.url | escape }}">{{ m.source | escape }}</a> · {{ m.citations }} citations · h-index {{ m.h_index }}
  {% if m.i10_index %} · i10-index {{ m.i10_index }}{% endif %}
  · Updated {{ m.updated }}
</p>
{% endif %}

<!-- Bibsearch Feature -->
<!-- {% include bib_search.liquid %} -->

<div class="publications">

{% bibliography %}

</div>

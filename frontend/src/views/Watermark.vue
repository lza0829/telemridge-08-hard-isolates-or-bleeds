<template>
  <div>
    <div class="page-head">
      <div>
        <h1>水位读</h1>
        <p>各端缓冲深度分格对照硬水位，并标明眼下跨端硬水听法。</p>
      </div>
      <button class="secondary" @click="load">刷新</button>
    </div>
    <div class="hero-strip" v-if="w">
      <div class="stat" v-for="c in w.cells" :key="c.id">
        <b>{{ c.depth }}</b>
        <span>
          {{ c.name }}深度
          <em class="tag" :class="c.over_hard ? 'bad' : 'ok'">{{ c.over_hard ? "触硬" : "未触硬" }}</em>
        </span>
      </div>
      <div class="stat"><b>{{ w.hard_water }}</b><span>硬水位</span></div>
      <div class="stat"><b>{{ w.soft_water }}</b><span>软水位</span></div>
      <div class="stat"><b>{{ w.buffer_cap }}</b><span>缓冲上限</span></div>
      <div class="stat">
        <b>{{ w.cross_hard }}</b
        ><span>跨端硬水听法</span>
      </div>
    </div>
    <div class="panel" v-if="w">
      <p>
        眼下走 <span class="tag" :class="w.cross_hard === '连坐' ? 'warn' : 'ok'">{{ w.cross_hard }}</span>
        <template v-if="w.cross_hard === '连坐'">：任一端触硬，他端写入同挡。</template>
        <template v-else>：各端只看自身深度触硬，他端触硬不拖。</template>
      </p>
      <p>
        分格深度：
        <span v-for="c in w.cells" :key="c.id" class="tag" :class="c.over_hard ? 'bad' : 'ok'">
          {{ c.name }} {{ c.depth }}/{{ w.hard_water }}
        </span>
      </p>
      <p class="msg">总深度 {{ w.depth }} / 上限 {{ w.buffer_cap }}（仅参考，裁决按各端分格深度）。</p>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { api } from "../api";
const w = ref(null);
async function load() {
  w.value = await api.get("/水位读");
}
onMounted(load);
</script>

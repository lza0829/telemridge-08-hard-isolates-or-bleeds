<template>
  <div>
    <div class="page-head">
      <div>
        <h1>入缓条</h1>
        <p>上行采样写入缓冲；硬水位时听背压骨裁决。</p>
      </div>
      <button class="secondary" @click="load">刷新</button>
    </div>
    <div class="panel">
      <div class="row">
        <label
          >端编号
          <input v-model.number="deviceId" type="number" min="1" />
        </label>
        <label
          >载荷
          <input v-model="payload" placeholder="如 温22.1" />
        </label>
        <button @click="send">写入入缓</button>
        <span class="tag">当前端：{{ currentDevice.name }}</span>
      </div>
      <p class="msg" :class="{ err }">{{ msg }}</p>
    </div>
    <div class="panel">
      <table>
        <thead>
          <tr>
            <th>序</th>
            <th>端</th>
            <th>载荷</th>
            <th>态</th>
            <th>时间</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in rows" :key="r.id">
            <td>{{ r.seq }}</td>
            <td>{{ r.device_name }}</td>
            <td>{{ r.payload }}</td>
            <td><span class="tag">{{ r.status }}</span></td>
            <td class="mono">{{ r.at }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref, watch } from "vue";
import { api } from "../api";
import { currentDevice } from "../current";

const rows = ref([]);
const deviceId = ref(currentDevice.value.id);
const payload = ref("温22.0");
const msg = ref("");
const err = ref(false);

watch(currentDevice, (d) => {
  deviceId.value = d.id;
});

async function load() {
  rows.value = await api.get("/入缓条");
}
async function send() {
  err.value = false;
  try {
    const r = await api.post("/入缓条", { device_id: deviceId.value, payload: payload.value });
    msg.value = `回执：${JSON.stringify(r)}`;
    await load();
  } catch (e) {
    err.value = true;
    msg.value = String(e.message || e);
  }
}
onMounted(load);
</script>

<template>
  <div>
    <div class="page-head">
      <div>
        <h1>端名册</h1>
        <p>设备登记与在线态，断线后入缓会进待补。</p>
      </div>
      <button class="secondary" @click="load">刷新</button>
    </div>
    <div class="panel">
      <p class="msg">
        当前端：<b>{{ currentDevice.name }}</b
        >（编号 {{ currentDevice.id }}）· 在甲乙间来回切换当前端，跨端硬水听法的裁决不随当前端换挡。
      </p>
      <table>
        <thead>
          <tr>
            <th>编号</th>
            <th>端名</th>
            <th>在线</th>
            <th>最近见到</th>
            <th>当前端</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="d in rows" :key="d.id" :class="{ current: d.id === currentDevice.id }">
            <td>{{ d.id }}</td>
            <td>{{ d.name }}</td>
            <td>
              <span class="tag" :class="d.online === '是' ? 'ok' : 'bad'">{{ d.online }}</span>
            </td>
            <td class="mono">{{ d.last_seen }}</td>
            <td>
              <span v-if="d.id === currentDevice.id" class="tag ok">当前</span>
              <button v-else class="secondary" @click="pick(d)">设为当前端</button>
            </td>
            <td class="row">
              <button @click="online(d.id)">标在线</button>
              <button class="secondary" @click="offline(d.id)">标离线</button>
            </td>
          </tr>
        </tbody>
      </table>
      <p class="msg" :class="{ err }">{{ msg }}</p>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { api } from "../api";
import { currentDevice, setCurrentDevice } from "../current";

const rows = ref([]);
const msg = ref("");
const err = ref(false);

async function load() {
  err.value = false;
  rows.value = await api.get("/端名册");
  msg.value = `共 ${rows.value.length} 台`;
}
function pick(d) {
  setCurrentDevice(d);
  msg.value = `当前端已切到 ${d.name}（跨端硬水听法不换挡）`;
}
async function online(id) {
  try {
    await api.post("/端名册/在线", { device_id: id });
    await load();
  } catch (e) {
    err.value = true;
    msg.value = String(e.message || e);
  }
}
async function offline(id) {
  try {
    await api.post("/端名册/离线", { device_id: id });
    await load();
  } catch (e) {
    err.value = true;
    msg.value = String(e.message || e);
  }
}
onMounted(load);
</script>

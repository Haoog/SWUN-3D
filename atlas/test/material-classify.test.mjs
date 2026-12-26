import test from 'node:test';
import assert from 'node:assert/strict';
import { classify } from '../src/atmosphere.js';

const glassTag = (name, rgb) => {
  const fn = classify(name);
  return fn(...rgb);
};

test('金属与奶油屋面不落入玻璃或广场砖缝铺装', () => {
  const metalCases = [
    ['风雨球场 · 奶油金属外屋面', [222, 202, 176]],
    ['风雨球场 · 奶油金属外屋面', [94, 120, 152]],
    ['北区乒乓球场 · 金属外屋面', [94, 120, 152]],
    ['北区乒乓球场 · 金属外屋面', [222, 202, 176]],
    ['北区乒乓球场 · 屋面与采光天窗', [94, 120, 152]],
    ['北区乒乓球场 · 屋面与采光天窗', [79, 104, 133]],
    ['北区排球·羽毛球场馆 · 蓝灰金属屋面与檐口', [116, 141, 149]],
  ];
  for (const [name, rgb] of metalCases) {
    const tag = glassTag(name, rgb);
    assert.notEqual(tag, 1, `${name} ${rgb} 不应判为玻璃`);
    assert.notEqual(tag, 12, `${name} ${rgb} 不应判为广场砖缝铺装`);
  }
});

test('天窗玻璃、幕墙、宿舍与教学楼真实玻璃保持 kind=1', () => {
  const glassCases = [
    ['北区乒乓球场 · 屋面与采光天窗', [185, 199, 210]],
    ['北区排球·羽毛球场馆 · 成排矩形采光窗与青色采光区', [110, 123, 128]],
    ['图书馆北馆 · 北馆南面 · 砖侧翼与二层馆间廊桥内接', [66, 93, 105]],
    ['图书馆南馆与钟塔 · 南馆西翼 · 进深错落与明德楼侧廊桥门洞', [66, 93, 105]],
    ['北区乒乓球场 · 外墙窗带与入口', [79, 100, 112]],
    ['图书馆北馆 · 北馆东端 · 转角连续玻璃幕墙', [82, 111, 125]],
    ['图书馆北馆 · 弧形玻璃', [66, 91, 120]],
    ['测试 · 玻璃窗', [69, 91, 142]],
    ['17栋 · 北区十七栋 · 外立面与入口', [71, 90, 96]],
    ['17栋 · 北区十七栋 · 外立面与入口', [86, 102, 108]],
    ['17栋 · 北区十七栋 · 外立面与入口', [69, 96, 111]],
    ['17栋 · 北区十七栋 · 外立面与入口', [100, 119, 130]],
    ['博识楼 · 红砖双翼', [82, 109, 124]],
    ['博识楼 · 实验翼 1 · 窗列', [104, 131, 149]],
  ];
  for (const [name, rgb] of glassCases) {
    assert.equal(glassTag(name, rgb), 1, `${name} ${rgb} 应为玻璃 kind=1`);
  }
});

test('明确金属屋面、墙面、窗框或地面组内的蓝色样本不被误判为玻璃', () => {
  const nonGlassCases = [
    ['风雨球场 · 奶油金属外屋面', [94, 120, 152]],
    ['北区乒乓球场 · 金属外屋面', [79, 104, 133]],
    ['北区排球·羽毛球场馆 · 蓝灰金属屋面与檐口', [94, 120, 152]],
    ['北区排球·羽毛球场馆 · 蓝灰金属屋面与檐口', [140, 165, 179]],
    ['北区乒乓球场 · 屋面与采光天窗', [94, 120, 152]],
    ['北区乒乓球场 · 外墙窗带与入口', [178, 188, 196]],
    ['北区乒乓球场 · 外墙窗带与入口', [63, 78, 88]],
    ['博闻楼 · 西 · 教室与楼梯窗', [79, 88, 91]],
    ['智远楼 · 湖面西翼砖柱与深格窗', [80, 92, 96]],
    ['智远楼 · 湖面西翼砖柱与深格窗', [57, 71, 76]],
    ['校园道路', [87, 97, 106]],
  ];
  for (const [name, rgb] of nonGlassCases) {
    assert.notEqual(glassTag(name, rgb), 1, `${name} ${rgb} 不应判为玻璃`);
  }
});

test('草地、沥青、运动场面层、树木与体育馆构件分类回归', () => {
  assert.equal(classify('校园草地')(0x89, 0xaa, 0x65), 8);
  assert.equal(classify('校园道路')(0x57, 0x61, 0x6a), 9);
  assert.equal(classify('篮球场 · 运动面')(71, 100, 133), 16);
  assert.equal(classify('风雨球场 · 风雨球场篮球运动面灰蓝底红边')(92, 102, 114), 16);
  assert.equal(classify('苗圃_ginkgo_5')(94, 132, 56), 3);
  assert.equal(classify('苗圃_platanus_2')(100, 130, 70), 5);
  assert.notEqual(classify('风雨球场 · 奶油金属外屋面')(222, 202, 176), 15);
  assert.equal(classify('风雨球场 · 奶油金属外屋面')(222, 202, 176), 0);
  assert.notEqual(classify('风雨球场 · 六榀弧形主桁架')(172, 182, 180), 12);
});

test('新图书馆玻璃在无窗字立面组判为玻璃而框色保持实体', () => {
  const facade = classify('图书馆南馆与钟塔 · 南馆西翼 · 进深错落与明德楼侧廊桥门洞');
  assert.equal(facade(0x42, 0x5d, 0x69), 1);
  assert.notEqual(facade(0x39, 0x4d, 0x55), 1);
});

test('紫叶李 redbud 紫叶判 kind=2 保留紫色与叶簇风动且树干不误判', () => {
  const leaf = classify('苗圃_redbud_0');
  assert.equal(leaf(0x4a, 0x27, 0x35), 2);
  assert.equal(leaf(0x63, 0x36, 0x47), 2);
  assert.equal(leaf(0x54, 0x48, 0x3b), 0);
  assert.equal(leaf(0x61, 0x51, 0x3e), 0);
  assert.equal(leaf(0x75, 0x66, 0x4c), 0);
  assert.equal(leaf(0xe6, 0xe3, 0xce), 0);
  const blueRib = classify('北区乒乓球场 · 屋面与采光天窗');
  assert.equal(blueRib(0x4f, 0x68, 0x85), 0);
  assert.equal(blueRib(0x5e, 0x70, 0x7e), 0);
});

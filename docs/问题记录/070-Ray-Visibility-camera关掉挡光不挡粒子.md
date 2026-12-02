---
id: docs.issue-070
title: "平面挡灯光却不挡粒子 —— Ray Visibility 按光线类型独立开关,camera 关了照样投影"
summary: "Cycles 对象可见性按 Camera/Shadow/Diffuse… 七类光线独立控制;visible_camera=False 的平面对相机隐身(visible_shadow=True 照样挡光投影),相机光线直接穿过它打到后面粒子。"
type: explanation
kind: note
status: active
owner: "@simiely"
topics: [blender, materials]
source_type: doc
source: "docs/问题记录/070-Ray-Visibility-camera关掉挡光不挡粒子.md"
last_reviewed: 2026-12-02
related: [docs.issue-061:see-also]
---

# 问题：平面挡灯光却不挡粒子 —— Ray Visibility 按光线类型独立开关

**TL;DR**:"挡光但不挡粒子"不是渲染 bug:`平面.001` 的 `visible_camera=False`(对相机隐身)、`visible_shadow=True`(照样挡光投影),相机光线被跳过直接打到后面的粒子。

- 问题:场景里一块平面能挡住灯光、在球体上正常投影,但粒子云在它后面却完整可见,像"穿模"
- 实测:`visible_camera=False  visible_shadow=True`,粒子对象全 True —— 与官方手册一致:"Objects can be set to be invisible to particular ray types… Camera makes the object visible in camera rays; Shadow enables the object to cast shadows"
- 根因:Cycles 的射线可见性是**七类光线独立开关**(Camera/Shadow/Diffuse/Glossy/Transmission/Volume Scatter + holdout);"对相机隐身但对光生效"正是这个机制的典型用法(官方举例就是"让发射网格对相机光线不可见")
- 解决:让平面也挡粒子 → 属性面板 Object Properties → Visibility → Ray Visibility 勾回 **Camera**;API:`ob.visible_camera = True`
- 预防:
  - 排查"看得见 X 但理应被 Y 挡住"类问题,第一步 dump 七项开关:

```python
print(ob.visible_camera, ob.visible_shadow, ob.visible_diffuse,
      ob.visible_glossy, ob.visible_transmission, ob.visible_volume_scatter, ob.is_holdout)
```

  - **实例继承父级开关**:给父空对象关某类光线,子实例一起隐 —— 批量隐身/恢复都走父级
  - "挡光不挡相机"也可主动利用:阴影 catcher、不可见挡光板都靠它

机制与通用判据见 [[K-0069]]；本条只保留本项目的触发条件与症状。

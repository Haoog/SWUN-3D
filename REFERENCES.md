# 制作参考

## 校园与镜头

项目根据公开地图、全景和航拍搭建校园。两条航线都从校门开始，沿连续的三维曲线飞行，最后回到入校前的同一机位。晴雨、日夜和四季被压缩在一趟飞行里。镜头的高度、速度、光线和积雪是为观赏设计的。

- 参考[浙大紫金港的校园飞行短片](https://www.douyin.com/video/7719107293715810186)安排入门、掠水、天气转换、绕塔和循环。参考[漫游犀浦的网页演示](https://www.douyin.com/video/7720501292095709157)设计俯瞰、步行、地点索引、小地图和室内入口。两支参考视频的画面、原声和模型都没有装入本项目。
- [西南民族大学校园地图入口](https://gis.swun.edu.cn/#/)、[2026 年春季校园航拍](https://www.bilibili.com/video/BV1jnAFzSEMg/)、[校园全景之一](https://720yun.com/t/c5aje0enOm5?scene_id=16401761) 和 [校园全景之二](https://720yun.com/t/c5aje0enOm5?scene_id=16401768) 用于核对分区、道路、沿湖视线和绿化。校方互动地图的直接访问有时受限，网页里的平面图由模型数据绘制。
- 校界和运动场比例参考 [OpenStreetMap 校区数据](https://www.openstreetmap.org/way/484351305)，© [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)（ODbL）。楼群、道路和树带位置另对照 [Esri World Imagery](https://www.arcgis.com/home/item.html?id=10df2279f9684e4a9f6a7f08febac2a9)。网页与短片使用重新搭建的几何模型，未附卫星底图。
- 南大门的校名塔与弧形钢拱参考[校方正面照片](https://gjc.swun.edu.cn/__local/A/F7/2B/7A8413BB84A880CB77CB8F869CD_B3C7FBA1_A89A0.jpg)。图书馆参考[馆方指南](https://lib.swun.edu.cn/_mediafile/tsg/2019/07/07/3qkuldgkmp.pdf)和[南馆照片](https://lib.swun.edu.cn/images/banner726.png)。腾飞广场的双鹰雕塑和铺地参考[较早的广场全景](https://www.vrqjcs.com/p/c761f3b65fdac266)，旗台和花坛结合春季航拍处理。
- 弧窗阅览室参考[馆方指南](https://lib.swun.edu.cn/_mediafile/tsg/2019/07/07/3qkuldgkmp.pdf#page=13)和[校报馆内资料](https://news.swun.edu.cn/__local/7/8D/35/3B5D4A36A6789DDF8E92B4BE605_359834E7_3628A4.pdf#page=2)。智远楼的教学用途可参见[校方活动记录](https://www.neac.gov.cn/seac/xwzx/202601/1186245.shtml)。两处室内均为示意空间，房间尺寸、家具、座位数和窗景由创作设定。

## 校区细节

- 结合[南门照片](https://www.sohu.com/a/941033761_121404568)、[公开全景](https://www.720yun.com/t/c5aje0enOm5?scene_id=16401759)和航拍参考复原门楼、腾飞广场、慧智楼及两栋教学楼间的庭院。临湖红色楼梯参考[校方供图](https://www.chinacacm.org/data/upload/image/20251030/1761804679853246.pdf#page=84)。
- [石榴籽广场](https://www.720yun.com/t/c5aje0enOm5?scene_id=16511501)、[春晖广场](https://www.720yun.com/t/c5aje0enOm5?scene_id=16528748)、[映月潭](https://www.720yun.com/t/c5aje0enOm5?scene_id=16528746)、[博知堂](https://www.720yun.com/t/c5aje0enOm5?scene_id=16528750)和[风雨球场](https://www.720yun.com/t/c5aje0enOm5?scene_id=16365856)的公开全景用于观察建筑外观、场地形状与相对位置。
- 部分影像拍摄时间较早。项目未做现场测绘，高度、背立面、室内、植物、宿舍分组和校外建筑均有近似处理。为连续漫游，部分台阶和入口设有简化坡道。平面图的上方为校园北区方向，不能用于实际导航。
- 项目以南区田径场为局部坐标原点，单位为米。网页用 Three.js 在浏览器中实时绘制，离线影片使用 Metal。光照与运动细节随渲染方式而异。网页公开版未包含电影及声音文件。

## 声音与素材

乐器单音及打击乐采样来自 Versilian Studios 的 [VCSL](https://github.com/sgossner/VCSL/blob/c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e/LICENSE) 和 [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE/blob/440300901dfe9275fd84e0b7763af1f8443ae62e/LICENSE)，采用 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)。

天空来自 [Poly Haven](https://polyhaven.com/license) 的四组 CC0 环境光贴图，分别为 [Kloofendal 48d Partly Cloudy](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky)、[Overcast Soil](https://polyhaven.com/a/overcast_soil_puresky)、[Wasteland Clouds](https://polyhaven.com/a/wasteland_clouds_puresky) 和 [Qwantani Dusk 1](https://polyhaven.com/a/qwantani_dusk_1_puresky)。网页内嵌 Three.js 和构建工具的许可文本。

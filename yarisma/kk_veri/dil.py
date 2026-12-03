"""Türkçe: atasözleri, deyimler, eş/zıt anlamlılar, yazım."""

# Atasözü; köşeli parantez içindeki kelime sorulur.
ATASOZLERI = [
    'Damlaya damlaya [göl] olur.', 'Sakla samanı, gelir [zamanı].', 'Ağaç yaşken [eğilir].',
    'Bir elin nesi var, iki elin [sesi] var.', 'Ayağını yorganına göre [uzat].', 'Komşu komşunun [külüne] muhtaçtır.',
    'Sütten ağzı yanan [yoğurdu] üfleyerek yer.', 'Dost kara günde [belli] olur.', 'Akıl akıldan [üstündür].',
    'Ak akçe kara gün [içindir].', 'Bin bilsen de bir bilene [danış].', 'Bugünün işini [yarına] bırakma.',
    'Çok yaşayan bilmez, çok [gezen] bilir.', 'Dağ dağa kavuşmaz, [insan] insana kavuşur.', 'Dereyi görmeden [paçaları] sıvama.',
    'Eşek hoşaftan ne [anlar].', 'Gülü seven [dikenine] katlanır.', 'Her yiğidin bir yoğurt [yiyişi] vardır.',
    'İşleyen demir [ışıldar].', 'Kervan yolda [düzülür].', 'Keskin sirke [küpüne] zarar.',
    'Mum dibine [ışık] vermez.', 'Nerde birlik orda [dirlik].', 'Öfkeyle kalkan [zararla] oturur.',
    'Söz gümüşse sükût [altındır].', 'Tatlı dil yılanı [deliğinden] çıkarır.', 'Üzüm üzüme baka baka [kararır].',
    'Yalancının mumu yatsıya kadar [yanar].', 'Zaman sana uymazsa sen [zamana] uy.', 'Ateş düştüğü yeri [yakar].',
    'Balık baştan [kokar].', 'Bal tutan [parmağını] yalar.', 'Can boğazdan [gelir].', 'Davulun sesi uzaktan [hoş] gelir.',
    'Denize düşen [yılana] sarılır.', 'El elden üstündür, [arşa] kadar.', 'Görünen köy [kılavuz] istemez.',
    'Güvenme varlığa düşersin [darlığa].', 'İki cambaz bir ipte [oynamaz].', 'Kaz gelecek yerden [tavuk] esirgenmez.',
    'Kedi uzanamadığı [ciğere] mundar der.', 'Körle yatan [şaşı] kalkar.', 'Laf ile peynir [gemisi] yürümez.',
    'Meyve veren ağacı [taşlarlar].', 'Ne ekersen onu [biçersin].', 'Olmaz olmaz deme, olmaz [olmaz].',
    'Parayı veren düdüğü [çalar].', 'Rüzgar eken [fırtına] biçer.', 'Su testisi su yolunda [kırılır].',
    'Şükür kişiyi [artırır].', 'Taşıma su ile değirmen [dönmez].', 'Üşenenin oğlu [kızı] olmaz.',
    'Vakit nakittir — eş anlamlısı: Zaman [paradır].', 'Yuvayı dişi kuş [yapar].', 'Zararın neresinden dönülse [kârdır].',
    'Acele işe şeytan [karışır].', 'Baba malı tez [tükenir].', 'Cahile söz anlatmak deveye [hendek] atlatmaktan güçtür.',
    'Çivi çiviyi [söker].', 'Dilin kemiği [yok].', 'Eski dost düşman [olmaz].', 'Fincancı katırlarını [ürkütme].',
    'Gönül ne kahve ister ne kahvehane, gönül [sohbet] ister, kahve bahane.', 'Herkes kendi [ölüsü] için ağlar.',
    'Isıracak it dişini [göstermez].', 'İnsan yedisinde neyse [yetmişinde] de odur.', 'Kol kırılır [yen] içinde.',
    'Misafir umduğunu değil, [bulduğunu] yer.', 'Nasihat istersen [ölüleri] seyret.',
    'Ölçme, biçme, [yüzü] güldürme.', 'Perşembenin gelişi [çarşambadan] bellidir.', 'Sabır acıdır, meyvesi [tatlıdır].',
    'Söz ola kese savaşı, söz ola kestire [başı].', 'Tavşan dağa küsmüş, dağın [haberi] olmamış.',
    'Utanmaz kişinin yüzüne [tükürmüşler], "yağmur yağıyor" demiş.', 'Yerin kulağı [var].', 'Zenginin malı züğürdün [çenesini] yorar.',
    'Aç ayı [oynamaz].', 'Bir musibet bin [nasihatten] iyidir.', 'Dervişin fikri ne ise [zikri] de odur.',
    'Eğri otur, doğru [konuş].', 'Gelen ağam, giden [paşam].', 'Hatasız kul [olmaz].', 'İt ürür, kervan [yürür].',
    'Kaş yapayım derken [göz] çıkarmak.', 'Mart kapıdan baktırır, kazma kürek [yaktırır].', 'Ne şiş yansın ne [kebap].',
    'Ortak gemisi yürür ama [batar].', 'Sağlık varlıktan [yeğdir].', 'Tencere yuvarlanmış, [kapağını] bulmuş.',
    'Yazın gölge hoş, kışın [çuha].', 'Akacak kan damarda [durmaz].', 'Gidenin arkasından [su] dökülür — bu bir gelenektir.',
]
ATASOZLERI = [a for a in ATASOZLERI if '—' not in a and 'deme, olmaz' not in a and 'Kaş yapayım' not in a]

# (deyim, anlamı)
DEYIMLER = [
    ('Etekleri zil çalmak', 'Çok sevinmek'), ('Kulak asmamak', 'Önemsememek, dinlememek'),
    ('Ağzı kulaklarına varmak', 'Çok sevinmek, gülümsemek'), ('Burnu havada olmak', 'Kibirli olmak'),
    ('Gözden düşmek', 'Değerini, itibarını yitirmek'), ('Ayağına çabuk olmak', 'Hızlı hareket etmek'),
    ('Dili tutulmak', 'Heyecan ya da şaşkınlıktan konuşamamak'), ('Eli açık olmak', 'Cömert olmak'),
    ('Eli sıkı olmak', 'Cimri olmak'), ('Göz yummak', 'Görmezden gelmek, hoş görmek'),
    ('Ağzında bakla ıslanmamak', 'Sır tutamamak'), ('Pireyi deve yapmak', 'Küçük bir şeyi abartmak'),
    ('Kılı kırk yarmak', 'Çok titiz davranmak'), ('Etekleri tutuşmak', 'Çok telaşlanmak'),
    ('Ateş pahası', 'Çok pahalı'), ('Burnundan solumak', 'Çok öfkeli olmak'),
    ('Kulağına küpe olmak', 'Bir olaydan ders almak'), ('Ayvayı yemek', 'Kötü bir duruma düşmek'),
    ('Dört gözle beklemek', 'Sabırsızlıkla beklemek'), ('İpe un sermek', 'Bahaneler bularak işi savsaklamak'),
    ('Nabzına göre şerbet vermek', 'Karşısındakinin hoşuna gidecek şekilde davranmak'),
    ('Sudan çıkmış balığa dönmek', 'Bulunduğu ortama uyum sağlayamamak'), ('Tepesi atmak', 'Birden öfkelenmek'),
    ('Yüzüne gözüne bulaştırmak', 'Bir işi beceremeyip bozmak'), ('Göze girmek', 'Beğeni ve güven kazanmak'),
    ('Çam devirmek', 'Düşüncesizce kırıcı söz söylemek'), ('Dut yemiş bülbüle dönmek', 'Susup hiç konuşmamak'),
    ('Ağzı süt kokmak', 'Çok genç ve deneyimsiz olmak'), ('Etliye sütlüye karışmamak', 'Hiçbir işe karışmamak'),
    ('Kırk dereden su getirmek', 'Bir şeyi yapmamak için türlü bahaneler bulmak'),
    ('Atı alan Üsküdar\'ı geçti', 'İş işten geçti'), ('Ayıkla pirincin taşını', 'İşin içinden çıkmak zor'),
    ('Bir çuval inciri berbat etmek', 'Emek verilmiş bir işi küçük bir hatayla bozmak'),
    ('Çizmeden yukarı çıkmak', 'Bilmediği konuda konuşmak'), ('Dalga geçmek', 'Biriyle alay etmek'),
    ('El üstünde tutmak', 'Çok değer vermek'), ('Fincancı katırlarını ürkütmek', 'Çıkarları zedelenecekleri kızdırmak'),
    ('Göbeğini kaşıyacak vakti olmamak', 'Çok meşgul olmak'), ('Hapı yutmak', 'Kurtuluşu olmayan kötü duruma düşmek'),
    ('İğneyle kuyu kazmak', 'Çok az imkanla, sabırla büyük iş yapmaya çalışmak'),
    ('Kafayı yemek', 'Aklını kaybedecek kadar çok düşünmek'), ('Kuyusunu kazmak', 'Gizlice birine zarar vermeye çalışmak'),
    ('Ödü kopmak', 'Çok korkmak'), ('Pabucu dama atılmak', 'Gözden düşmek, yerine başkası geçmek'),
    ('Sırtı yere gelmemek', 'Hiç yenilmemek'), ('Şapa oturmak', 'Güç bir durumda kalmak'),
    ('Taş çatlasa', 'En fazla, olsa olsa'), ('Üstüne tuz biber ekmek', 'Var olan sıkıntıyı artırmak'),
    ('Yaka silkmek', 'Bıkmak, usanmak'), ('Zılgıt yemek', 'Azar işitmek'), ('Ağzının payını vermek', 'Haddini bildirmek'),
    ('Başından aşkın olmak', 'Pek çok olmak (iş için)'), ('Cin fikirli olmak', 'Çok zeki ve kurnaz olmak'),
    ('Dilinde tüy bitmek', 'Aynı şeyi söylemekten bıkmak'), ('Elini sıcak sudan soğuk suya sokmamak', 'Hiçbir işe yardım etmemek'),
    ('Gözünü budaktan sakınmamak', 'Hiçbir tehlikeden korkmamak'), ('Havanda su dövmek', 'Sonuçsuz bir işle uğraşmak'),
    ('İki ayağını bir pabuca sokmak', 'Birini çok sıkıştırmak, acele ettirmek'), ('Kabak tadı vermek', 'Bıktırıcı hale gelmek'),
    ('Leb demeden leblebiyi anlamak', 'Çok çabuk kavramak'), ('Minareyi çalan kılıfını hazırlar', 'Kötü iş yapan önceden bahanesini bulur'),
    ('Nalıncı keseri gibi kendine yontmak', 'Hep kendi çıkarını düşünmek'), ('Oltaya gelmek', 'Kandırılmak, tuzağa düşmek'),
    ('Parmak ısırtmak', 'Hayranlık uyandırmak'), ('Sinek avlamak', 'İşsiz kalmak, boş oturmak'),
    ('Tereyağından kıl çeker gibi', 'Kolayca, sorun çıkarmadan'), ('Yağmurdan kaçarken doluya tutulmak', 'Küçük bir kötülükten kaçarken daha büyüğüne yakalanmak'),
    ('Zurnanın zırt dediği yer', 'İşin en can alıcı noktası'), ('Ağzı kara', 'Hep kötü haber veren kimse'),
    ('Baltayı taşa vurmak', 'Bilmeden kırıcı söz söylemek'), ('Can kulağıyla dinlemek', 'Büyük dikkatle dinlemek'),
    ('Deveye hendek atlatmak', 'Çok zor bir işi başarmaya çalışmak'), ('Gözü kara', 'Hiçbir şeyden çekinmeyen'),
    ('Hesabını bilmek', 'Tutumlu davranmak'), ('Kalbi kırılmak', 'Gücenmek'), ('Ateşle oynamak', 'Tehlikeli işe girişmek'),
]

# (kelime, eş anlamlısı)
ES_ANLAMLI = [
    ('Siyah', 'Kara'), ('Beyaz', 'Ak'), ('Kırmızı', 'Al'), ('Okul', 'Mektep'), ('Öğrenci', 'Talebe'), ('Öğretmen', 'Muallim'),
    ('Cevap', 'Yanıt'), ('Soru', 'Sual'), ('Hediye', 'Armağan'), ('Kalp', 'Yürek'), ('Yaşlı', 'İhtiyar'), ('Hekim', 'Doktor'),
    ('Irmak', 'Nehir'), ('Sözcük', 'Kelime'), ('Ülke', 'Memleket'), ('Konuk', 'Misafir'), ('Barış', 'Sulh'), ('Savaş', 'Harp'),
    ('Yıl', 'Sene'), ('Akıl', 'Us'), ('Doğa', 'Tabiat'), ('Örnek', 'Misal'), ('Uygarlık', 'Medeniyet'), ('Bilim', 'İlim'),
    ('Yoksul', 'Fakir'), ('Zengin', 'Varlıklı'), ('Hızlı', 'Süratli'), ('Güç', 'Kuvvet'), ('Neden', 'Sebep'), ('Yanlış', 'Hata'),
    ('Ödül', 'Mükafat'), ('Özgür', 'Hür'), ('Özgürlük', 'Hürriyet'), ('Toplum', 'Cemiyet'), ('Ulus', 'Millet'), ('Yaşam', 'Hayat'),
    ('Düş', 'Rüya'), ('Sınav', 'İmtihan'), ('Olanak', 'İmkan'), ('Başarı', 'Muvaffakiyet'), ('Kent', 'Şehir'), ('Kanıt', 'Delil'),
    ('Çaba', 'Gayret'), ('İzin', 'Müsaade'), ('Ünlü', 'Meşhur'), ('Sevinç', 'Neşe'), ('Duygu', 'His'), ('Düşünce', 'Fikir'),
    ('Eser', 'Yapıt'), ('Şiir', 'Nazım'), ('Yazar', 'Muharrir'), ('Anı', 'Hatıra'), ('Gelenek', 'Anane'), ('Tutsak', 'Esir'),
    ('Sorun', 'Problem'), ('Amaç', 'Gaye'), ('Ilık', 'Ilıman'), ('Kuşku', 'Şüphe'), ('Olay', 'Hadise'), ('Anlam', 'Mana'),
]

# (kelime, zıt anlamlısı)
ZIT_ANLAMLI = [
    ('Uzun', 'Kısa'), ('Sıcak', 'Soğuk'), ('Genç', 'Yaşlı'), ('Zengin', 'Fakir'), ('Ağır', 'Hafif'), ('Derin', 'Sığ'),
    ('Geniş', 'Dar'), ('Kolay', 'Zor'), ('Erken', 'Geç'), ('Tatlı', 'Acı'), ('Islak', 'Kuru'), ('Cesur', 'Korkak'),
    ('Cömert', 'Cimri'), ('Dost', 'Düşman'), ('Gece', 'Gündüz'), ('Giriş', 'Çıkış'), ('Kazanç', 'Kayıp'), ('Sevgi', 'Nefret'),
    ('Barış', 'Savaş'), ('Bilgili', 'Cahil'), ('Çalışkan', 'Tembel'), ('Doğru', 'Yanlış'), ('Gerçek', 'Hayal'), ('İleri', 'Geri'),
    ('Kaba', 'Kibar'), ('Neşeli', 'Hüzünlü'), ('Olumlu', 'Olumsuz'), ('Özel', 'Genel'), ('Somut', 'Soyut'), ('Taze', 'Bayat'),
    ('Ucuz', 'Pahalı'), ('Var', 'Yok'), ('Yüksek', 'Alçak'), ('Ön', 'Arka'), ('Kalın', 'İnce'), ('Sert', 'Yumuşak'),
    ('Dolu', 'Boş'), ('Açık', 'Kapalı'), ('Temiz', 'Kirli'), ('Yeni', 'Eski'), ('Hızlı', 'Yavaş'), ('Güçlü', 'Güçsüz'),
    ('Aydınlık', 'Karanlık'), ('Uyanık', 'Uykulu'), ('İyimser', 'Kötümser'), ('Alçakgönüllü', 'Kibirli'), ('Kalabalık', 'Tenha'),
    ('Masum', 'Suçlu'), ('Tutumlu', 'Savurgan'), ('Gelir', 'Gider'), ('Alıcı', 'Satıcı'), ('Başlangıç', 'Bitiş'),
]

# (doğru yazım, yanlış yazımlar)
YAZIM = [
    ('Herkes', ['Herkez', 'Her kes', 'Herkeş']), ('Yalnız', ['Yanlız', 'Yalınız', 'Yanız']), ('Yanlış', ['Yalnış', 'Yanlıs', 'Yalnıs']),
    ('Şoför', ['Şöför', 'Şöfor', 'Şofor']), ('Kirpik', ['Kirbik', 'Kırpık', 'Kirpık']), ('Orijinal', ['Orjinal', 'Orijinel', 'Orjinel']),
    ('Eşofman', ['Eşortman', 'Eşorfman', 'Eşofmen']), ('Sürpriz', ['Süpriz', 'Sürpiriz', 'Süpürüz']), ('Mütevazı', ['Mütevazi', 'Mütavazı', 'Mütevazzı']),
    ('Kılavuz', ['Klavuz', 'Kılağuz', 'Kulavuz']), ('Kirli', ['Kiri', 'Kırli', 'Kilri']), ('Laboratuvar', ['Labaratuvar', 'Laboratuar', 'Labratuvar']),
    ('Entelektüel', ['Entellektüel', 'Entelektüal', 'Antelektüel']), ('Egzoz', ['Egsoz', 'Eksoz', 'Egzos']), ('Kibrit', ['Kiprit', 'Kibirit', 'Kıbrit']),
    ('Restoran', ['Restorant', 'Resturan', 'Restorand']), ('Tıraş', ['Traş', 'Tıraj', 'Tiraş']), ('Antrenör', ['Antrönör', 'Antranör', 'Antrenor']),
    ('Profesör', ['Proföser', 'Prefesör', 'Profösör']), ('Kahvaltı', ['Kahfaltı', 'Kavaltı', 'Kahvaltu']), ('Meyve', ['Meyva', 'Meyfe', 'Meyye']),
    ('Hiçbir', ['Hiç bir', 'Hiçbiri', 'Hiçbür']), ('Birkaç', ['Bir kaç', 'Birkac', 'Birköç']), ('Pek çok', ['Pekçok', 'Pek cok', 'Pekcok']),
    ('Her şey', ['Herşey', 'Her sey', 'Herşei']), ('Bugün', ['Bu gün', 'Bügün', 'Bugun']), ('Yalnızca', ['Yanlızca', 'Yalnışca', 'Yalnısca']),
    ('Yaşıt', ['Yaşdaş', 'Yaşıd', 'Yaşid']), ('Kompozisyon', ['Kompezisyon', 'Kompozüsyon', 'Kompozisiyon']), ('Akşam', ['Akşamm', 'Aksam', 'Akşan']),
    ('Süpermarket', ['Süper market', 'Supermarket', 'Süpermarkat']), ('Makine', ['Makina', 'Makıne', 'Makinah']), ('Kontrol', ['Kontröl', 'Kontral', 'Kotrol']),
    ('Prosedür', ['Porsedür', 'Prosödür', 'Prosedur']), ('Sandviç', ['Sandöviç', 'Sandviş', 'Sanviç']), ('Steril', ['Stril', 'Sterıl', 'Isteril']),
    ('Psikoloji', ['Pisikoloji', 'Psikolöji', 'Psikologi']), ('Spesifik', ['Spesifık', 'Spesıfik', 'Spesfik']), ('Ambulans', ['Ambülans', 'Anbulans', 'Ambulanz']),
    ('Kuaför', ['Kuvaför', 'Kaför', 'Kuafor']), ('Döküman', ['Doküman', 'Dökuman', 'Doküman']),
]
# "Döküman" yanlış (doğrusu Doküman) — listeden çıkar
YAZIM = [y for y in YAZIM if y[0] != 'Döküman']
YAZIM.append(('Doküman', ['Döküman', 'Dokuman', 'Dökümen']))







import re
import bs4

import ssl

from aiohttp import ClientSession, TCPConnector


from the_tools import logging, split_group_names
from classes import lesson, Group, Spec, Day

URL_doc_files = "https://lesmeh.edu35.ru/59-raspisanie-za"
teachers_URL = "https://lesmeh.edu35.ru/images/rasp/Raspisanie/hp.htm"
express_URL = "https://lesmeh.edu35.ru/images/rasp/Raspisanie/hg.htm"



sessAion : ClientSession



async def init_parser():

    global session

    ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)

    ssl_context.check_hostname = False

    ssl_context.verify_mode = ssl.CERT_NONE

    session = ClientSession(connector=TCPConnector(ssl=ssl_context))


async def parse_true_links() -> list[str]:

    try:

        async with session.get(URL_doc_files) as response:

            content = await response.content.read()

            if response.status != 200:

                print("not 200")

                return

            site_code = content.decode()

            at_urls : list[str] = re.findall('"at_url" href=".*?"', site_code)

            urls_parsed = []

            for at_url in at_urls:

                url_strip = at_url.split("href=\"")[1][:-1]

                # print(url_strip)

                filename = url_strip.split("article/59/")[1]

                ext = filename.split(".")[-1]

                if not ext.startswith("x"):

                    continue

                date_found = re.findall("\\b(\d{2}\.\d{2})\\b", filename)
              

                if ("article/59/расписание" in url_strip) or date_found:

                    urls_parsed.append(at_url.split('"')[-2])

            return urls_parsed


    except Exception as e:

        print(f"ERROR: {e}")
        await logging(f"ERROR: {e}\n")

        return



async def parse_express_lessons():

    express_lessons = Day()

    async with session.get(express_URL) as response:

        content = await response.content.read()

        soup = bs4.BeautifulSoup(content, "html.parser")

        date = soup.find("li", class_ = "zgr").text

        short_date : str = re.findall("\d{2}.\d{2}", date)[0]

        finded = soup.find_all("td")[3:]  #, title = "Текущее расписание на неделю")
        finded_count = len(finded)

        offset = 0

        _break = False
        
        for n in range(finded_count):

            if _break:

                break

            obj = finded[offset + n]

            if obj.get("rowspan", None):

                group_spec = obj.text[0:2]

                if not express_lessons.get(group_spec):

                    express_lessons[group_spec] = Spec()

                group_names = await split_group_names(obj.text)   # !!!
                group_names_text = ",".join(group_names)
                group = Group(True)

                for group_name in group_names:

                    express_lessons[group_spec][group_name] = group

                offset += 1
          

                next_obj = finded[offset + n]

                while not (next_obj.get("rowspan", None)):

                    offset += 1


                    if offset + n >= finded_count:

                        _break = True

                        break

                    if next_obj.get("align", None) == "center":

                        les_num = int(next_obj.text)

                        lesson_elem = finded[offset + n]

                        if lesson_elem.get("colspan", None) == "2":

                            if lesson_elem.get("class", None)[0] == "nul":

                                # pare_string = "XX"

                                les = None
                                cab = None
                                teacher = None

                            else:

                                parts_of_elem = re.findall(">.*?<", str(lesson_elem))
                                lesson_parts = [i[1:-1] for i in parts_of_elem if i not in ["><", "> <"]]

                                if len(lesson_parts) < 3:

                                    cab = None
                                    les, teacher = lesson_parts

                                else:

                                    les, cab, teacher = lesson_parts


                                # pare_string = " - ".join([i[1:-1] for i in parts_of_elem if i not in ["><", "> <"]])

                            if (les_num == 0) and (les == None):

                                pass
                            
                            else:

                                # text += f"{pare_num} | {pare_string}\n"
                                
                                group[les_num] = lesson(les, cab, teacher)
                    
                        elif lesson_elem.get("colspan", None) == "1":

                            if lesson_elem.get("class", None)[0] == "nul":

                                # pare_string_1 = "XX"

                                les_1 = None
                                cab_1 = None
                                teacher_1 = None

                            else:

                                parts_of_elem_1 = re.findall(">.*?<", str(lesson_elem))
                                lesson_parts_1 = [i[1:-1] for i in parts_of_elem_1 if i not in ["><", "> <"]]
                                
                                if len(lesson_parts_1) < 3:

                                    cab_1 = None
                                    les_1, teacher_1 = lesson_parts_1

                                else:
                                      
                                    les_1, cab_1, teacher_1 = lesson_parts_1
                                # pare_string_1 = " - ".join()

                            offset += 1
                            lesson_elem_next = finded[offset + n]

                            if lesson_elem_next.get("class", None)[0] == "nul":

                                # pare_string_1 = "XX"

                                les_2 = None
                                cab_2 = None
                                teacher_2 = None

                            else:

                                parts_of_elem_2 = re.findall(">.*?<", str(lesson_elem_next))
                                lesson_parts_2 = [i[1:-1] for i in parts_of_elem_2 if i not in ["><", "> <"]]
                                
                                if len(lesson_parts_2) < 3:

                                    cab_2 = None
                                    les_2, teacher_2 = lesson_parts_2

                                else:
                                      
                                    les_2, cab_2, teacher_2 = lesson_parts_2
                                    # les_2, cab_2, teacher_2 = [i[1:-1] for i in parts_of_elem_2 if i not in ["><", "> <"]]

                            group[les_num] = lesson(les_1 = les_1, cab_1 = cab_1, teacher_1 = teacher_1,
                                                    les_2 = les_2, cab_2 = cab_2, teacher_2 = teacher_2)

                        if les_num > 0:
                            
                            express_lessons.les_to_tch_les(group[les_num], group_names_text, les_num)    

                    next_obj = finded[offset + n]

                offset -= 1

    ### del empty lessons from end
                
    # breaked = False
                
    for spec_name, spec in express_lessons.items():

        for group_name, group in spec.items():

            for les_num in sorted(group.keys(), reverse = True):

                les = group[les_num]

                if les.les or les.les_1 or les.les_2:

                    # breaked = True
                    break

                else:

                    del group[les_num]
            


    return short_date, express_lessons





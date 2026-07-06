import { history } from 'umi';
import { Modal, } from 'antd';
import * as service from '../services/user';
import {getStore} from '../utils/storageutil';
import DateTime from '../components/comp/DateTime';
import { DefLat, DefLon, DefGpsLat, DefGpsLon, } from '../utils/constants';


function newEmptyChartFields(){
	let now = new DateTime();
	const fields = {
		birth: {
			value: now,
			name: ['birth'],
		},
		zone: {
			value: now.zone,
			name: ['zone'],
		},
		lat: {
			value: DefLat,
			name: ['lat'],
		},
		lon: {
			value: DefLon,
			name: ['lon'],
		},
		gpsLat: {
			value: DefGpsLat,
			name: ['gpsLat'],
		},
		gpsLon: {
			value: DefGpsLon,
			name: ['gpsLon'],
		},
		pos: {
			value: null,
			name: ['pos'],
		},
		name: {
			value: null,
			name: ['name'],
		},
		isPub: {
			value: 0,
			name: ['isPub'],
		},
		gender: {
			value: -1,
			name: ['gender'],
		},
		group: {
			value: null,
			name: ['group'],
		},
		doubingSu28: {
			value: 0,
			name: ['doubingSu28'],
		},
		creator: {
			value: null,
			name: ['creator'],
		},
		updateTime: {
			value: null,
			name: ['updateTime'],
		},
		cid: {
			value: null,
			name: ['cid'],
		},
		memoAstro:{
			value: null,
			name: ['memoAstro'],
		},
		memoBaZi:{
			value: null,
			name: ['memoBaZi'],
		},
		memoZiWei:{
			value: null,
			name: ['memoZiWei'],
		},
		memo74:{
			value: null,
			name: ['memo74'],
		},
		memoGua:{
			value: null,
			name: ['memoGua'],
		},
		memoLiuReng:{
			value: null,
			name: ['memoLiuReng'],
		},
		memoQiMeng:{
			value: null,
			name: ['memoQiMeng'],
		},
		memoSuZhan:{
			value: null,
			name: ['memoSuZhan'],
		},

	};

	return fields;
}

let now = new DateTime();

export default { 
	namespace: 'user',
	state:{
		token: null,
		charts: [],
		userInfo: null,
		admin: false,
		pageSize: 30,
		pageIndex: 1,
		total: 0,

		bookshelf: [],
		currentBook: null,

		bookFields: {
			bookId: {
				value: null,
				name: ['bookId'],
			},
			name: {
				value: null,
				name: ['name'],
			},
			author: {
				value: null,
				name: ['author'],
			},
			img: {
				value: null,
				name: ['img'],
			},
		},

		pwdFields:{
            oldPwd: {
				value: null,
				name: ['oldPwd'],
            },
            newPwd: {
				value: null,
				name: ['newPwd'],
            },
            newPwdAgain: {
				value: null,
				name: ['newPwdAgain'],
            },
		},

		currentChart: {
			birth: {
				value: now,
				name: ['birth'],
			},
			zone: {
				value: now.zone,
				name: ['zone'],
			},
			lat: {
				value: DefLat,
				name: ['lat'],
			},
			lon: {
				value: DefLon,
				name: ['lon'],
			},
			gpsLat: {
				value: DefGpsLat,
				name: ['gpsLat'],
			},
			gpsLon: {
				value: DefGpsLon,
				name: ['gpsLon'],
			},
			name: {
				value: null,
				name: ['name'],
			},
			pos: {
				value: null,
				name: ['pos'],
			},
			gender: {
				value: -1,
				name: ['gender'],
			},
			isPub: {
				value: 0,
				name: ['isPub'],
			},
			cid: {
				value: null,
				name: ['cid'],
			},
			doubingSu28: {
				value: 0,
				name: ['doubingSu28'],
			},
			creator: {
				value: null,
				name: ['creator'],
			},
			group: {
				value: null,
				name: ['group'],
			},
			updateTime: {
				value: null,
				name: ['updateTime'],
			},

			memoZiWei:{
				value: null,
				name: ['memoZiWei'],
			},
			memoBaZi:{
				value: null,
				name: ['memoBaZi'],
			},
			memoAstro:{
				value: null,
				name: ['memoAstro'],
			},
			memo74:{
				value: null,
				name: ['memo74'],
			},
			memoGua:{
				value: null,
				name: ['memoGua'],
			},
			memoLiuReng:{
				value: null,
				name: ['memoLiuReng'],
			},
			memoQiMeng:{
				value: null,
				name: ['memoQiMeng'],
			},
			memoSuZhan:{
				value: null,
				name: ['memoSuZhan'],
			},

		},

	},
	

	reducers: {
		save(state, {payload: values}){
			let st = { ...state, ...values, };
			return st;
		},
	},

	effects: {
		*newCurrentChart({ payload: values }, { call, put }){
			const store = getStore();
			const astrostate = store.astro;
			const fld = astrostate.fields;
			let date = fld.date.value.format('YYYY-MM-DD');
			let time = fld.date.value.format('HH:mm:ss');
			let birth = date + ' ' + time;
			let chart = newEmptyChartFields();
			let tm = new DateTime();
			tm.setZone(fld.zone.value);
			chart.birth.value = tm.parse(birth, 'YYYY-MM-DD HH:mm:ss');
			chart.zone.value = tm.zone;
			chart.lat.value = fld.lat.value;
			chart.lon.value = fld.lon.value;
			chart.doubingSu28 = fld.doubingSu28.value;
			chart.group.value = fld.group.value;
			if(fld.group && !(fld.group.value instanceof Array)){
				try{
					chart.group.value = JSON.parse(fld.group.value);
					if(chart.group.value){
						if(chart.group.value.length === undefined || chart.group.value.length === null){
							chart.group.value = null;
						}
					}
				}catch(e){
					chart.group.value = null;
				}
			}
			chart.memo74.value = fld.memo74.value;
			chart.memoBaZi.value = fld.memoBaZi.value;
			chart.memoZiWei.value = fld.memoZiWei.value;
			chart.memoAstro.value = fld.memoAstro.value;
			chart.memoGua.value = fld.memoGua.value;
			chart.memoLiuReng.value = fld.memoLiuReng.value;
			chart.memoQiMeng.value = fld.memoQiMeng.value;
			chart.memoSuZhan.value = fld.memoSuZhan.value;

			yield put({
                type: 'save',
                payload: {  
					currentChart: chart,
                },
			});
			
			yield put({
                type: 'astro/save',
                payload: {  
					currentChart: chart,
                },
            });

		},

		*setCurrentChart({ payload: values }, { call, put }){
			let tm = new DateTime();
			tm.setZone(values.zone);
			let chart = newEmptyChartFields();
			if(values.birth instanceof DateTime){
				chart.birth.value = values.birth;
			}else{
				chart.birth.value = tm.parse(values.birth, 'YYYY-MM-DD HH:mm:ss');
			}
			chart.zone.value = tm.zone;
			chart.lat.value = values.lat;
			chart.lon.value = values.lon;
			chart.gpsLat.value = values.gpsLat;
			chart.gpsLon.value = values.gpsLon;
			chart.name.value = values.name;
			chart.pos.value = values.pos;
			chart.gender.value = parseInt(values.gender +'');
			chart.isPub.value = parseInt(values.isPub + '');
			chart.cid.value = values.cid;
			chart.creator.value = values.creator;
			chart.updateTime.value = values.updateTime;
			chart.doubingSu28.value = values.doubingSu28 ? values.doubingSu28 : 0;
			chart.group.value = values.group;
			if(values.group && !(values.group instanceof Array)){
				try{
					chart.group.value = JSON.parse(values.group);
					if(chart.group.value){
						if(chart.group.value.length === undefined || chart.group.value.length === null){
							chart.group.value = null;
						}
					}
				}catch(e){
					chart.group.value = null;
				}
			}

			chart.memo74.value = values.memo74;
			chart.memoBaZi.value = values.memoBaZi;
			chart.memoZiWei.value = values.memoZiWei;
			chart.memoAstro.value = values.memoAstro;
			chart.memoGua.value = values.memoGua;
			chart.memoLiuReng.value = values.memoLiuReng;
			chart.memoQiMeng.value = values.memoQiMeng;
			chart.memoSuZhan.value = values.memoSuZhan;

			yield put({
                type: 'save',
                payload: {  
					currentChart: chart,
                },
            });

			let val = {
				currentChart: chart,
			};
			if(values.drawerVisible){
				val.drawerVisible = values.drawerVisible;
			}

			yield put({
                type: 'astro/save',
                payload: val,
            });

			yield put({
                type: 'astro/fetchByChartData',
                payload: values,
            });

		},

		*searchCharts({ payload: values }, { call, put }){
			const param = {
				...values,
			};
			const store = getStore();
			const state = store.user;
			if(param.PageIndex === undefined || param.PageIndex === null){
				param.PageIndex = state.pageIndex;
				param.PageSize = state.pageSize;
			}
			if(param.name === undefined || param.name === null || param.name === ''){
				yield put({
					type: 'fetchCharts',
					payload: param,
				});
				return;
			}
			
			const { Result } = yield call(service.fetchAllowedCharts, param);
            yield put({
                type: 'save',
                payload: {  
					charts: Result.List,
					total: Result.Total,
					pageIndex: param.PageIndex,
					pageSize: param.PageSize,
                },
            });

		},

		*fetchCharts({ payload: values }, { call, put }){
			const param = {
				...values,
			};
			const store = getStore();
			const state = store.user;
			if(param.PageIndex === undefined || param.PageIndex === null){
				param.PageIndex = state.pageIndex;
				param.PageSize = state.pageSize;
			}
			const { Result } = yield call(service.getUserCharts, param);

			yield put({
                type: 'save',
                payload: {  
					charts: Result.List,
					total: Result.Total,
					pageIndex: param.PageIndex,
					pageSize: param.PageSize,
                },
            });

		},

		*addChart({ payload: values }, { call, put }){
			const param = {
				...values,
			};
			if(values.birth){
				param.birth = values.birth.format('YYYY-MM-DD HH:mm:ss');
				param.zone = values.birth.zone;
			}

			const { Result } = yield call(service.addChart, param);

            yield put({
                type: 'astro/openDrawer',
                payload: {
					key: 'chartlist'
				},
            });
			 
            yield put({
                type: 'app/checkOnlyUser',
                payload: {},
            });
			
		},

		*updateChart({ payload: values }, { call, put }){
			const param = {
				...values,
			};
			if(values.birth){
				param.birth = values.birth.format('YYYY-MM-DD HH:mm:ss');
				param.zone = values.birth.zone;
			}

			const { Result } = yield call(service.updateChart, param);

            yield put({
                type: 'astro/openDrawer',
                payload: {
					key: 'chartlist'
				},
			});

            yield put({
                type: 'astro/fetchByChartData',
                payload: {
					...values,
					birth: param.birth,
					zone: param.zone,
				},
            });

			yield put({
                type: 'app/checkOnlyUser',
                payload: {},
            });

		},

		*saveMemo({ payload: values }, { call, put }){
			const param = {
				cid: values.cid,
				type: values.type,
				memo: values.memo,
			};

			const { Result } = yield call(service.saveMemo, param);

			Modal.info({
				title: '批注保存成功。'
			});

            const store = getStore();
			const currentChart = store.user.currentChart;
			let type = values.type;
			if(type === 0){
				currentChart.memoAstro.value = values.orgMemo;
			}else if(type === 1){
				currentChart.memoBaZi.value = values.orgMemo;
			}else if(type === 2){
				currentChart.memoZiWei.value = values.orgMemo;
			}else if(type === 3){
				currentChart.memo74.value = values.orgMemo;
			}else if(type === 4){
				currentChart.memoGua.value = values.orgMemo;
			}else if(type === 5){
				currentChart.memoLiuReng.value = values.orgMemo;
			}else if(type === 6){
				currentChart.memoQiMeng.value = values.orgMemo;
			}else if(type === 7){
				currentChart.memoSuZhan.value = values.orgMemo;
			}

			yield put({
                type: 'save',
                payload: {
					currentChart: currentChart,
				},
            });

			yield put({
                type: 'astro/save',
                payload: {  
					currentChart: currentChart,
                },
            });

		},

		*deleteChart({ payload: values }, { call, put }){
			const param = {
				cid: values.cid,
			};

			const { Result } = yield call(service.deleteChart, param);

            yield put({
                type: 'astro/openDrawer',
                payload: {
					key: 'chartlist'
				},
            });

		},

		*changePwd({ payload: values }, { call, put }){
            let params = {
                OldPwd: values.oldPwd,
                NewPwd: values.newPwd,
			};
			
			const { Result } = yield call(service.changepwd, params);

            yield put({
                type: 'astro/closeDrawer',
                payload: {},
            });

		},

		*changeParams({ payload: values }, { call, put }){
			const param = {
				...values,
			};

			const { Result } = yield call(service.changeparams, param);

			yield put({
                type: 'astro/closeDrawer',
                payload: {},
            });

		},

		*listBooks({ payload: values }, { call, put }){
			const param = {
				Name: values.name,
			};

			const { Result } = yield call(service.listBooks, param);
			Result.Books.map((book, idx)=>{
				book.catalog = JSON.parse(book.catalog);
			});
			yield put({
                type: 'save',
                payload: {  
					bookshelf: Result.Books,
                },
            });
		},

		*deleteBook({ payload: values }, { call, put }){
			const param = {
				BookId: values.bookId,
			};

			const { Result } = yield call(service.deleteBook, param);
			Result.Books.map((book, idx)=>{
				book.catalog = JSON.parse(book.catalog);
			});
			yield put({
                type: 'save',
                payload: {  
					bookshelf: Result.Books,
                },
            });
		},

		*removeBook({ payload: values }, { call, put }){
			const param = {
				BookId: values.bookId,
			};

			const { Result } = yield call(service.removeBook, param);
			Result.Books.map((book, idx)=>{
				book.catalog = JSON.parse(book.catalog);
			});
			yield put({
                type: 'save',
                payload: {  
					bookshelf: Result.Books,
                },
            });
		},

		*updateBook({ payload: values }, { call, put }){
			const store = getStore();
			const userstate = store.getState().user;
			const fld = userstate.bookFields;
            let params = {
				BookId: fld.bookId.value,
                Name: values.name,
                Author: values.author,
			};
			
			const { Result } = yield call(service.updateBook, params);
			Result.Books.map((book, idx)=>{
				book.catalog = JSON.parse(book.catalog);
			});
			yield put({
                type: 'save',
                payload: {  
					bookshelf: Result.Books,
                },
			});

		},

		*readBook({ payload: values }, { call, put }){
			yield put({
                type: 'save',
                payload: {  
					currentBook: values,
                },
			});

		},

	}

}
